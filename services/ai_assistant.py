"""Entry point + LLM Scheduler per l'elaborazione messaggi WhatsApp.

Flusso:
1. Trova/crea paziente, logga messaggio in arrivo
2. Costruisce system prompt con info studio + stato paziente
3. Chiama GPT con tools (tool_choice=required) → GPT ritorna N tool_calls
4. Se rispondi_paziente → messaggio diretto, skip step 5
5. Altrimenti esegue tool_calls → chiama GPT per risposta finale
6. Logga risposta, ritorna
"""

import json
import os
import logging
from datetime import datetime

from openai import OpenAI
from sqlalchemy.orm import Session

from database import (
    Paziente, Studio, Servizio, Appuntamento, MessaggioLog,
    StatoAppuntamento, DirezioneMessaggio,
)
from services import tools
from services import calendar_sync

logger = logging.getLogger(__name__)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

SEP_HEAVY = "=" * 72
SEP_LIGHT = "-" * 72

# ---------- Tools schema per OpenAI ----------

TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "rispondi_paziente",
            "description": (
                "Invia un messaggio diretto al paziente. "
                "Usa per saluti, risposte generiche, domande di chiarimento, "
                "info urgenze, o qualsiasi risposta che non richiede operazioni."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "messaggio": {
                        "type": "string",
                        "description": "Il testo del messaggio da inviare al paziente",
                    },
                },
                "required": ["messaggio"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "registra_paziente",
            "description": "Registra o aggiorna nome e cognome del paziente nel sistema.",
            "parameters": {
                "type": "object",
                "properties": {
                    "nome": {"type": "string", "description": "Nome di battesimo"},
                    "cognome": {"type": "string", "description": "Cognome"},
                },
                "required": ["nome"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lista_servizi",
            "description": "Restituisce tutti i servizi offerti dallo studio con prezzi e durate.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cerca_disponibilita",
            "description": (
                "Cerca orari disponibili per un servizio. "
                "Se data non specificata, mostra i prossimi giorni con disponibilita."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "servizio": {"type": "string", "description": "Nome del servizio (es. Pulizia dentale)"},
                    "data": {"type": "string", "description": "Data YYYY-MM-DD, opzionale"},
                },
                "required": ["servizio"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "prenota_appuntamento",
            "description": (
                "Prenota un appuntamento per il paziente. "
                "Richiede che il paziente sia registrato con nome e cognome. "
                "Se il paziente non e' registrato, chiama prima registra_paziente."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "servizio": {"type": "string", "description": "Nome del servizio"},
                    "data": {"type": "string", "description": "Data YYYY-MM-DD"},
                    "ora": {"type": "string", "description": "Orario HH:MM"},
                },
                "required": ["servizio", "data", "ora"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cancella_appuntamento",
            "description": "Cancella il prossimo appuntamento attivo del paziente.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "sposta_appuntamento",
            "description": "Sposta il prossimo appuntamento attivo del paziente a una nuova data e ora.",
            "parameters": {
                "type": "object",
                "properties": {
                    "nuova_data": {"type": "string", "description": "Nuova data YYYY-MM-DD"},
                    "nuova_ora": {"type": "string", "description": "Nuovo orario HH:MM"},
                },
                "required": ["nuova_data", "nuova_ora"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cerca_appuntamenti",
            "description": "Mostra gli appuntamenti futuri del paziente.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
]

# Mappa nome tool → funzione (rispondi_paziente gestito a parte)
TOOL_DISPATCH = {
    "registra_paziente": tools.registra_paziente,
    "lista_servizi": tools.lista_servizi,
    "cerca_disponibilita": tools.cerca_disponibilita,
    "prenota_appuntamento": tools.prenota_appuntamento,
    "cancella_appuntamento": tools.cancella_appuntamento,
    "sposta_appuntamento": tools.sposta_appuntamento,
    "cerca_appuntamenti": tools.cerca_appuntamenti,
}


# ---------- System prompt ----------

def _build_system_prompt(db: Session, paziente: Paziente) -> str:
    """Costruisce il system prompt con info studio e stato paziente."""
    studio = db.query(Studio).first()
    nome_studio = studio.nome if studio else "Studio Dentistico"
    telefono = studio.telefono if studio else ""
    orari = f"{studio.orario_apertura}-{studio.orario_chiusura}" if studio else "09:00-18:00"
    giorni = studio.giorni_lavorativi if studio else "lun-ven"

    # Stato paziente
    if paziente.nome == "Nuovo" and paziente.cognome == "Paziente":
        stato_paz = "PAZIENTE NON REGISTRATO (nome sconosciuto). Chiedi il nome SOLO al momento di confermare una prenotazione."
    else:
        stato_paz = f"Paziente: {paziente.nome} {paziente.cognome} (tel: {paziente.telefono})"

    # Appuntamenti attivi
    appuntamenti = (
        db.query(Appuntamento)
        .filter(
            Appuntamento.paziente_id == paziente.id,
            Appuntamento.stato.in_([StatoAppuntamento.PRENOTATO, StatoAppuntamento.CONFERMATO]),
            Appuntamento.data_ora > datetime.now(),
        )
        .order_by(Appuntamento.data_ora)
        .limit(3)
        .all()
    )
    if appuntamenti:
        app_info = []
        for a in appuntamenti:
            srv = db.query(Servizio).get(a.servizio_id)
            nome_srv = srv.nome if srv else "N/A"
            app_info.append(f"  - {nome_srv} il {a.data_ora.strftime('%d/%m/%Y alle %H:%M')}")
        app_str = "Appuntamenti futuri:\n" + "\n".join(app_info)
    else:
        app_str = "Nessun appuntamento futuro."

    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    return (
        f'Sei l\'assistente dello studio dentistico "{nome_studio}".\n'
        f"Telefono studio: {telefono}\n"
        f"Orari: {orari}, giorni: {giorni}\n"
        f"Data e ora attuali: {now}\n\n"
        f"{stato_paz}\n"
        f"{app_str}\n\n"
        "REGOLE GENERALI:\n"
        "- Rispondi SEMPRE in italiano, in modo cordiale e professionale.\n"
        "- Risposte brevi e chiare.\n"
        "- Puoi chiamare PIU' FUNZIONI contemporaneamente nello stesso turno.\n"
        "- NON dare consigli medici. Per urgenze, dai il numero dello studio.\n\n"

        "QUANDO CHIAMARE OGNI FUNZIONE:\n\n"

        "rispondi_paziente(messaggio):\n"
        "  Usa per: saluti, domande generiche, chiedere chiarimenti, rispondere a urgenze.\n"
        "  Usa ANCHE quando ti manca un'informazione per procedere.\n"
        "  Il tuo messaggio finira' nella cronologia: al turno successivo vedrai la risposta\n"
        "  del paziente e potrai chiamare le funzioni operative.\n\n"

        "registra_paziente(nome, cognome):\n"
        "  Chiama SEMPRE quando il paziente dice il suo nome (es. 'Sono Mario Rossi'), anche insieme ad altro.\n"
        "  Registrare NON significa chiedere. Se il paziente si presenta spontaneamente, registralo SUBITO.\n"
        "  NON inventare nomi. NON chiamare se il paziente non si e' presentato.\n\n"

        "cerca_disponibilita(servizio, data?):\n"
        "  Chiama SOLO se il paziente ha ESPLICITAMENTE detto il nome del servizio.\n"
        "  NON indovinare o inventare il servizio. Se il paziente dice 'avete posto domani?'\n"
        "  senza specificare il servizio, NON chiamare questa funzione: usa rispondi_paziente\n"
        "  per chiedere quale servizio desidera.\n"
        "  Se non ha specificato la data, ometti il parametro data (verranno mostrati i prossimi giorni).\n\n"

        "prenota_appuntamento(servizio, data, ora):\n"
        "  Chiama SOLO se hai TUTTI e 3: servizio + data + ora, tutti detti esplicitamente dal paziente.\n"
        "  Il paziente DEVE essere registrato (nome noto). Se non lo e', usa rispondi_paziente\n"
        "  per chiedergli nome e cognome SOLO a questo punto, non prima.\n"
        "  Se manca qualche info, usa rispondi_paziente per chiederla.\n\n"

        "cancella_appuntamento():\n"
        "  Chiama quando il paziente vuole cancellare il suo appuntamento.\n\n"

        "sposta_appuntamento(nuova_data, nuova_ora):\n"
        "  Chiama SOLO se hai nuova data + nuova ora. Se mancano, chiedi con rispondi_paziente.\n\n"

        "lista_servizi():\n"
        "  Chiama quando il paziente chiede quali servizi offrite o i prezzi.\n\n"

        "cerca_appuntamenti():\n"
        "  Chiama quando il paziente chiede i suoi appuntamenti futuri.\n\n"

        "PRIORITA' NELLA CONVERSAZIONE DI PRENOTAZIONE:\n"
        "  1. Servizio → se manca, chiedi quale servizio\n"
        "  2. Data/ora → cerca disponibilita, proponi orari\n"
        "  3. Nome → chiedi nome e cognome SOLO quando sei pronto a confermare la prenotazione\n"
        "  NON DOMANDARE il nome all'inizio. Ma se il paziente lo dice spontaneamente, registralo SUBITO con registra_paziente.\n\n"

        "ESEMPI:\n\n"

        "1) Paziente: 'Avete posto domani alle 15?'\n"
        "   → Manca il servizio. Chiama:\n"
        "   rispondi_paziente(messaggio='Buongiorno! Per quale servizio desidera prenotare?')\n\n"

        "2) Paziente (dopo esempio 1): 'Pulizia dentale'\n"
        "   → Dalla cronologia sai che vuole domani alle 15. Chiama:\n"
        "   cerca_disponibilita(servizio='Pulizia dentale', data='2026-02-28')\n\n"

        "3) Paziente (dopo aver scelto un orario): 'Quello delle 16'\n"
        "   → Paziente NON registrato? Chiama:\n"
        "   rispondi_paziente(messaggio='Perfetto, le 16:00! Per confermare la prenotazione, avrei bisogno del suo nome e cognome.')\n"
        "   → Paziente GIA' registrato? Chiama:\n"
        "   prenota_appuntamento(servizio='Pulizia dentale', data='2026-02-28', ora='16:00')\n\n"

        "4) Paziente: 'Sono Andrea Barral'\n"
        "   → Dalla cronologia sai che voleva pulizia dentale domani alle 16. Chiama:\n"
        "   registra_paziente(nome='Andrea', cognome='Barral') + prenota_appuntamento(servizio='Pulizia dentale', data='2026-02-28', ora='16:00')\n\n"

        "5) Paziente gia' registrato: 'Pulizia dentale domani alle 10'\n"
        "   → Hai tutto. Chiama direttamente:\n"
        "   prenota_appuntamento(servizio='Pulizia dentale', data='...', ora='10:00')"
    )


def _get_conversazione_recente(db: Session, paziente_id: int) -> list[dict]:
    """Recupera ultimi messaggi come lista di messaggi OpenAI."""
    messaggi = (
        db.query(MessaggioLog)
        .filter(MessaggioLog.paziente_id == paziente_id)
        .order_by(MessaggioLog.timestamp.desc())
        .limit(10)
        .all()
    )
    result = []
    for m in reversed(messaggi):
        role = "user" if m.direzione == DirezioneMessaggio.IN else "assistant"
        result.append({"role": role, "content": m.testo[:300]})
    return result


# ---------- Helpers ----------

def _trova_o_crea_paziente(db: Session, telefono: str) -> Paziente:
    """Trova un paziente per telefono o ne crea uno nuovo."""
    paziente = db.query(Paziente).filter(Paziente.telefono == telefono).first()
    if not paziente:
        paziente = Paziente(
            nome="Nuovo",
            cognome="Paziente",
            telefono=telefono,
            whatsapp_id=telefono.lstrip("+"),
        )
        db.add(paziente)
        db.commit()
        db.refresh(paziente)
        logger.info("  -> Nuovo paziente creato (ID: %d)", paziente.id)
    return paziente


def _logga_messaggio(db: Session, paziente_id: int | None,
                     direzione: DirezioneMessaggio, testo: str,
                     wa_message_id: str | None = None):
    """Salva un messaggio nel log."""
    msg = MessaggioLog(
        paziente_id=paziente_id,
        direzione=direzione,
        testo=testo,
        whatsapp_message_id=wa_message_id,
    )
    db.add(msg)
    db.commit()


# ---------- Entry point ----------

async def processa_messaggio(
    telefono: str, testo: str, db: Session, wa_message_id: str | None = None
) -> str:
    """Processa un messaggio in arrivo da un paziente."""
    logger.info(SEP_HEAVY)
    logger.info("MESSAGGIO IN ARRIVO")
    logger.info("  Telefono: %s", telefono)
    logger.info("  Testo: \"%s\"", testo)

    # 1. Trova o crea paziente
    paziente = _trova_o_crea_paziente(db, telefono)
    logger.info("  Paziente: %s %s (ID: %d)", paziente.nome, paziente.cognome, paziente.id)
    logger.info(SEP_LIGHT)
    logger.info("ELABORAZIONE")

    # 2. Logga messaggio in arrivo
    _logga_messaggio(db, paziente.id, DirezioneMessaggio.IN, testo, wa_message_id)

    try:
        # 3. Esegui LLM scheduler
        risposta = _esegui_scheduler(telefono, testo, db, paziente)

    except Exception as e:
        logger.error("  ERRORE: %s", e, exc_info=True)
        risposta = (
            "Mi scusi, si è verificato un problema tecnico. "
            "La prego di riprovare tra qualche istante o contattare lo studio."
        )

    # 4. Logga risposta in uscita
    _logga_messaggio(db, paziente.id, DirezioneMessaggio.OUT, risposta)

    logger.info(SEP_LIGHT)
    logger.info("RISPOSTA")
    for line in risposta.split("\n"):
        logger.info("  %s", line)
    logger.info(SEP_HEAVY)

    return risposta


def _esegui_scheduler(telefono: str, testo: str, db: Session, paziente: Paziente) -> str:
    """Esegue il ciclo LLM scheduler: tools → risultati → risposta."""
    if not OPENAI_API_KEY:
        logger.warning("OPENAI_API_KEY mancante")
        return "Mi scusi, il servizio non e' disponibile al momento. Contatti lo studio direttamente."

    client = OpenAI(api_key=OPENAI_API_KEY)

    # System prompt + conversazione recente + messaggio corrente
    system_prompt = _build_system_prompt(db, paziente)
    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(_get_conversazione_recente(db, paziente.id))
    messages.append({"role": "user", "content": testo})

    # Step 1: LLM decide quali tools chiamare (obbligatorio)
    logger.info("  -> Scheduler: invio a GPT con %d tools (required)", len(TOOLS_SCHEMA))
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        tools=TOOLS_SCHEMA,
        tool_choice="required",
        temperature=0.3,
        max_tokens=300,
    )

    assistant_msg = response.choices[0].message
    logger.info("  -> Scheduler: %d tool calls", len(assistant_msg.tool_calls or []))

    # Step 2: Esegui tutti i tool calls, salva risultati in cache
    risposta_diretta = None
    tool_results = {}

    for tool_call in assistant_msg.tool_calls:
        func_name = tool_call.function.name
        try:
            args = json.loads(tool_call.function.arguments)
        except json.JSONDecodeError:
            args = {}

        logger.info("  -> Tool: %s(%s)", func_name, args)

        if func_name == "rispondi_paziente":
            risposta_diretta = args.get("messaggio", "")
            tool_results[tool_call.id] = {"ok": True}
            logger.info("  -> rispondi_paziente: messaggio diretto")
            continue

        func = TOOL_DISPATCH.get(func_name)
        if func:
            result = func(db=db, telefono=telefono, **args)
        else:
            result = {"errore": f"Funzione '{func_name}' non trovata"}

        tool_results[tool_call.id] = result
        logger.info("  -> Risultato: %s", json.dumps(result, ensure_ascii=False)[:200])

    # Se l'unica chiamata era rispondi_paziente → ritorna subito
    if risposta_diretta is not None and all(
        tc.function.name == "rispondi_paziente" for tc in assistant_msg.tool_calls
    ):
        return risposta_diretta.strip()

    # Step 3: Costruisci messaggi con risultati CACHATI e genera risposta
    messages.append(assistant_msg)
    for tool_call in assistant_msg.tool_calls:
        messages.append({
            "role": "tool",
            "tool_call_id": tool_call.id,
            "content": json.dumps(tool_results[tool_call.id], ensure_ascii=False),
        })

    logger.info("  -> Scheduler: genero risposta finale")
    final_response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        temperature=0.5,
        max_tokens=400,
    )

    risposta = final_response.choices[0].message.content or ""
    return risposta.strip()


# Mantenuta per compatibilita con dashboard/API (routers/api.py)
def crea_appuntamento_da_conferma(
    db: Session, telefono: str, servizio_nome: str,
    data_str: str, ora_str: str
) -> Appuntamento | None:
    """Crea un appuntamento - usato dalla dashboard/API."""
    paziente = db.query(Paziente).filter(Paziente.telefono == telefono).first()
    if not paziente:
        return None

    servizio = db.query(Servizio).filter(Servizio.nome.ilike(f"%{servizio_nome}%")).first()
    if not servizio:
        return None

    data_ora = datetime.strptime(f"{data_str} {ora_str}", "%Y-%m-%d %H:%M")

    titolo = f"{servizio.nome} - {paziente.nome} {paziente.cognome}"
    descrizione = f"Paziente: {paziente.nome} {paziente.cognome}\nTel: {paziente.telefono}"
    event_id = calendar_sync.crea_evento(titolo, data_ora, servizio.durata_minuti, descrizione)

    appuntamento = Appuntamento(
        paziente_id=paziente.id,
        servizio_id=servizio.id,
        data_ora=data_ora,
        durata_minuti=servizio.durata_minuti,
        stato=StatoAppuntamento.PRENOTATO,
        google_event_id=event_id,
    )
    db.add(appuntamento)
    db.commit()
    db.refresh(appuntamento)
    return appuntamento
