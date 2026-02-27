"""Funzioni pure chiamabili dall'LLM scheduler via tool calling.

Ogni funzione riceve db + telefono + params specifici, ritorna dict JSON-serializzabile.
"""

import logging
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from database import (
    Paziente, Appuntamento, Servizio, Studio,
    StatoAppuntamento,
)
from services import calendar_sync

logger = logging.getLogger(__name__)


def _get_studio(db: Session) -> Studio | None:
    return db.query(Studio).first()


def _get_paziente(db: Session, telefono: str) -> Paziente | None:
    return db.query(Paziente).filter(Paziente.telefono == telefono).first()


def _get_appuntamenti_attivi(db: Session, paziente_id: int) -> list[Appuntamento]:
    return (
        db.query(Appuntamento)
        .filter(
            Appuntamento.paziente_id == paziente_id,
            Appuntamento.stato.in_([StatoAppuntamento.PRENOTATO, StatoAppuntamento.CONFERMATO]),
            Appuntamento.data_ora > datetime.now(),
        )
        .order_by(Appuntamento.data_ora)
        .limit(5)
        .all()
    )


# ---------- Tool functions ----------


def registra_paziente(db: Session, telefono: str, nome: str, cognome: str = "") -> dict:
    """Registra o aggiorna nome e cognome del paziente."""
    paziente = _get_paziente(db, telefono)
    if not paziente:
        return {"ok": False, "errore": "Paziente non trovato"}

    paziente.nome = nome.strip()
    if cognome.strip():
        paziente.cognome = cognome.strip()
    db.commit()

    nome_completo = f"{paziente.nome} {paziente.cognome}".strip()
    logger.info("    -> registra_paziente: %s (%s)", nome_completo, telefono)
    return {"ok": True, "nome_completo": nome_completo}


def lista_servizi(db: Session, telefono: str) -> dict:
    """Restituisce tutti i servizi offerti dallo studio con prezzi e durate."""
    servizi = db.query(Servizio).all()
    logger.info("    -> lista_servizi: %d servizi trovati", len(servizi))
    return {
        "servizi": [
            {
                "nome": s.nome,
                "durata_minuti": s.durata_minuti,
                "prezzo_euro": s.prezzo,
                "richiamo_giorni": s.intervallo_richiamo_giorni,
            }
            for s in servizi
        ]
    }


def cerca_disponibilita(db: Session, telefono: str,
                         servizio: str, data: str | None = None) -> dict:
    """Cerca slot disponibili per un servizio. Se data non specificata, cerca prossimi giorni."""
    studio = _get_studio(db)
    orario_ap = studio.orario_apertura if studio else "09:00"
    orario_ch = studio.orario_chiusura if studio else "18:00"
    giorni_lav = (studio.giorni_lavorativi if studio else "lun,mar,mer,gio,ven").split(",")

    # Trova servizio nel DB
    srv = db.query(Servizio).filter(Servizio.nome.ilike(f"%{servizio}%")).first()
    durata = srv.durata_minuti if srv else 30
    nome_servizio = srv.nome if srv else servizio

    # Se data specificata, cerca slot per quel giorno
    if data:
        logger.info("    -> cerca_disponibilita: %s il %s (durata=%d)", nome_servizio, data, durata)
        slot = calendar_sync.get_slot_liberi(data, durata, orario_ap, orario_ch)
        if slot:
            return {
                "servizio": nome_servizio,
                "durata_minuti": durata,
                "disponibilita": [{
                    "data": data,
                    "orari": [s["inizio"] for s in slot[:8]],
                }],
            }
        # Nessuno slot per la data richiesta → cerca alternative
        logger.info("    -> Nessuno slot il %s, cerco alternative", data)

    # Cerca nei prossimi giorni lavorativi
    giorno_map = {0: "lun", 1: "mar", 2: "mer", 3: "gio", 4: "ven", 5: "sab", 6: "dom"}
    if data:
        try:
            data_base = datetime.strptime(data, "%Y-%m-%d")
        except ValueError:
            data_base = datetime.now()
    else:
        data_base = datetime.now()

    logger.info("    -> cerca_disponibilita: cerco prossimi slot per %s da %s", nome_servizio, data_base.strftime("%Y-%m-%d"))
    proposte = []
    for i in range(0 if not data else 1, 15):
        data_check = data_base + timedelta(days=i)
        if giorno_map.get(data_check.weekday(), "") not in giorni_lav:
            continue
        data_check_str = data_check.strftime("%Y-%m-%d")
        slot = calendar_sync.get_slot_liberi(data_check_str, durata, orario_ap, orario_ch)
        if slot:
            proposte.append({
                "data": data_check_str,
                "giorno": data_check.strftime("%A %d/%m"),
                "orari": [s["inizio"] for s in slot[:5]],
            })
            if len(proposte) >= 3:
                break

    result = {
        "servizio": nome_servizio,
        "durata_minuti": durata,
        "disponibilita": proposte,
    }
    if data and not any(p["data"] == data for p in proposte):
        result["nota"] = f"Nessuna disponibilita per il {data}, mostrate alternative"
    return result


def prenota_appuntamento(db: Session, telefono: str,
                          servizio: str, data: str, ora: str) -> dict:
    """Prenota un appuntamento. Richiede paziente registrato (nome noto)."""
    paziente = _get_paziente(db, telefono)
    if not paziente:
        return {"ok": False, "errore": "paziente_non_trovato"}

    if paziente.nome == "Nuovo" and paziente.cognome == "Paziente":
        return {
            "ok": False,
            "errore": "nome_richiesto",
            "messaggio": "Per confermare la prenotazione serve il nome del paziente. Chiedi nome e cognome.",
        }

    srv = db.query(Servizio).filter(Servizio.nome.ilike(f"%{servizio}%")).first()
    if not srv:
        return {"ok": False, "errore": "servizio_non_trovato", "messaggio": f"Servizio '{servizio}' non trovato"}

    try:
        data_ora = datetime.strptime(f"{data} {ora}", "%Y-%m-%d %H:%M")
    except ValueError:
        return {"ok": False, "errore": "data_invalida", "messaggio": "Formato data/ora non valido"}

    # Crea evento Google Calendar
    titolo = f"{srv.nome} - {paziente.nome} {paziente.cognome}"
    descrizione = f"Paziente: {paziente.nome} {paziente.cognome}\nTel: {paziente.telefono}"
    logger.info("    -> prenota_appuntamento: %s per %s il %s alle %s", srv.nome, paziente.nome, data, ora)
    event_id = calendar_sync.crea_evento(titolo, data_ora, srv.durata_minuti, descrizione)

    appuntamento = Appuntamento(
        paziente_id=paziente.id,
        servizio_id=srv.id,
        data_ora=data_ora,
        durata_minuti=srv.durata_minuti,
        stato=StatoAppuntamento.PRENOTATO,
        google_event_id=event_id,
    )
    db.add(appuntamento)
    db.commit()
    db.refresh(appuntamento)

    logger.info("    -> Appuntamento #%d creato", appuntamento.id)
    return {
        "ok": True,
        "appuntamento": {
            "id": appuntamento.id,
            "servizio": srv.nome,
            "data": data_ora.strftime("%d/%m/%Y"),
            "ora": data_ora.strftime("%H:%M"),
            "durata_minuti": srv.durata_minuti,
            "prezzo_euro": srv.prezzo,
        },
    }


def cancella_appuntamento(db: Session, telefono: str) -> dict:
    """Cancella il prossimo appuntamento attivo del paziente."""
    paziente = _get_paziente(db, telefono)
    if not paziente:
        return {"ok": False, "errore": "Paziente non trovato"}

    appuntamenti = _get_appuntamenti_attivi(db, paziente.id)
    if not appuntamenti:
        return {"ok": False, "errore": "Nessun appuntamento futuro da cancellare"}

    prossimo = appuntamenti[0]
    srv = db.query(Servizio).get(prossimo.servizio_id)
    nome_servizio = srv.nome if srv else "N/A"

    if prossimo.google_event_id:
        logger.info("    -> cancella_evento(event_id=%s)", prossimo.google_event_id)
        calendar_sync.cancella_evento(prossimo.google_event_id)

    prossimo.stato = StatoAppuntamento.CANCELLATO
    db.commit()

    logger.info("    -> Appuntamento #%d cancellato", prossimo.id)
    return {
        "ok": True,
        "cancellato": {
            "servizio": nome_servizio,
            "data": prossimo.data_ora.strftime("%d/%m/%Y"),
            "ora": prossimo.data_ora.strftime("%H:%M"),
        },
    }


def sposta_appuntamento(db: Session, telefono: str,
                         nuova_data: str, nuova_ora: str) -> dict:
    """Sposta il prossimo appuntamento attivo a una nuova data/ora."""
    paziente = _get_paziente(db, telefono)
    if not paziente:
        return {"ok": False, "errore": "Paziente non trovato"}

    appuntamenti = _get_appuntamenti_attivi(db, paziente.id)
    if not appuntamenti:
        return {"ok": False, "errore": "Nessun appuntamento futuro da spostare"}

    prossimo = appuntamenti[0]
    srv = db.query(Servizio).get(prossimo.servizio_id)
    nome_servizio = srv.nome if srv else "N/A"
    durata = srv.durata_minuti if srv else 30

    try:
        nuova_data_ora = datetime.strptime(f"{nuova_data} {nuova_ora}", "%Y-%m-%d %H:%M")
    except ValueError:
        return {"ok": False, "errore": "Formato data/ora non valido"}

    vecchia_data = prossimo.data_ora.strftime("%d/%m/%Y alle %H:%M")
    logger.info("    -> sposta_appuntamento #%d: %s -> %s %s", prossimo.id, vecchia_data, nuova_data, nuova_ora)

    # Aggiorna Google Calendar
    if prossimo.google_event_id:
        calendar_sync.aggiorna_evento(prossimo.google_event_id, nuova_data_ora, durata)
    else:
        titolo = f"{nome_servizio} - {paziente.nome} {paziente.cognome}"
        descrizione = f"Paziente: {paziente.nome} {paziente.cognome}\nTel: {paziente.telefono}"
        event_id = calendar_sync.crea_evento(titolo, nuova_data_ora, durata, descrizione)
        prossimo.google_event_id = event_id

    prossimo.data_ora = nuova_data_ora
    db.commit()

    return {
        "ok": True,
        "spostato": {
            "servizio": nome_servizio,
            "da": vecchia_data,
            "nuova_data": nuova_data_ora.strftime("%d/%m/%Y"),
            "nuova_ora": nuova_data_ora.strftime("%H:%M"),
        },
    }


def cerca_appuntamenti(db: Session, telefono: str) -> dict:
    """Restituisce gli appuntamenti futuri del paziente."""
    paziente = _get_paziente(db, telefono)
    if not paziente:
        return {"appuntamenti": []}

    appuntamenti = _get_appuntamenti_attivi(db, paziente.id)
    logger.info("    -> cerca_appuntamenti: %d attivi per %s", len(appuntamenti), telefono)
    return {
        "appuntamenti": [
            {
                "servizio": (db.query(Servizio).get(a.servizio_id).nome
                             if db.query(Servizio).get(a.servizio_id) else "N/A"),
                "data": a.data_ora.strftime("%d/%m/%Y"),
                "ora": a.data_ora.strftime("%H:%M"),
                "stato": a.stato.value,
            }
            for a in appuntamenti
        ]
    }
