"""
Google Calendar - Demo connessione con Service Account
======================================================
Prerequisiti:
    pip install google-api-python-client google-auth

Uso:
    1. Metti il file credentials.json nella stessa cartella
    2. Modifica CALENDAR_ID con il tuo
    3. python google_calendar_demo.py
"""

import datetime
import json
import sys
from pathlib import Path

# --- CONFIGURAZIONE ---
CREDENTIALS_FILE = "credentials.json"  # il file scaricato da Google Cloud Console
CALENDAR_ID = "barral.and@gmail.com"    # <-- CAMBIA CON IL TUO CALENDAR ID


def get_calendar_service():
    """Crea connessione autenticata a Google Calendar."""
    from google.oauth2 import service_account
    from googleapiclient.discovery import build

    credentials = service_account.Credentials.from_service_account_file(
        CREDENTIALS_FILE,
        scopes=["https://www.googleapis.com/auth/calendar"]
    )
    service = build("calendar", "v3", credentials=credentials)
    return service


def lista_eventi_oggi(service):
    """Legge gli eventi di oggi dal calendario."""
    oggi = datetime.date.today()
    time_min = datetime.datetime.combine(oggi, datetime.time.min).isoformat() + "Z"
    time_max = datetime.datetime.combine(oggi, datetime.time.max).isoformat() + "Z"

    risultato = service.events().list(
        calendarId=CALENDAR_ID,
        timeMin=time_min,
        timeMax=time_max,
        singleEvents=True,
        orderBy="startTime"
    ).execute()

    eventi = risultato.get("items", [])

    if not eventi:
        print("📅 Nessun evento oggi.")
    else:
        print(f"📅 {len(eventi)} eventi oggi:")
        for evento in eventi:
            inizio = evento["start"].get("dateTime", evento["start"].get("date"))
            print(f"   • {inizio} - {evento.get('summary', '(senza titolo)')}")

    return eventi


def crea_appuntamento(service, titolo, data, ora_inizio, ora_fine, descrizione=""):
    """
    Crea un appuntamento sul calendario.

    Args:
        titolo: es. "Pulizia dentale - Mario Rossi"
        data: es. "2026-03-05"
        ora_inizio: es. "10:00"
        ora_fine: es. "10:30"
        descrizione: note opzionali
    """
    evento = {
        "summary": titolo,
        "description": descrizione,
        "start": {
            "dateTime": f"{data}T{ora_inizio}:00",
            "timeZone": "Europe/Rome",
        },
        "end": {
            "dateTime": f"{data}T{ora_fine}:00",
            "timeZone": "Europe/Rome",
        },
    }

    evento_creato = service.events().insert(
        calendarId=CALENDAR_ID,
        body=evento
    ).execute()

    print(f"✅ Appuntamento creato: {titolo}")
    print(f"   📅 {data} dalle {ora_inizio} alle {ora_fine}")
    print(f"   🔗 {evento_creato.get('htmlLink')}")

    return evento_creato


def slot_liberi(service, data, durata_minuti=30, ora_inizio_giornata="09:00", ora_fine_giornata="18:00"):
    """
    Trova gli slot liberi in una data.

    Args:
        data: es. "2026-03-05"
        durata_minuti: durata dello slot richiesto
        ora_inizio_giornata: apertura studio
        ora_fine_giornata: chiusura studio

    Returns:
        Lista di tuple (inizio, fine) con gli slot disponibili
    """
    time_min = f"{data}T{ora_inizio_giornata}:00+01:00"
    time_max = f"{data}T{ora_fine_giornata}:00+01:00"

    # Usa freebusy per trovare i blocchi occupati
    body = {
        "timeMin": time_min,
        "timeMax": time_max,
        "items": [{"id": CALENDAR_ID}]
    }

    risultato = service.freebusy().query(body=body).execute()
    occupati = risultato["calendars"][CALENDAR_ID]["busy"]

    # Genera tutti gli slot possibili
    inizio_giornata = datetime.datetime.fromisoformat(f"{data}T{ora_inizio_giornata}:00+01:00")
    fine_giornata = datetime.datetime.fromisoformat(f"{data}T{ora_fine_giornata}:00+01:00")
    durata = datetime.timedelta(minutes=durata_minuti)

    # Converti occupati in datetime
    blocchi_occupati = []
    for blocco in occupati:
        # Python 3.10 non gestisce la "Z" finale, la sostituiamo con +00:00
        b_inizio = datetime.datetime.fromisoformat(blocco["start"].replace("Z", "+00:00"))
        b_fine = datetime.datetime.fromisoformat(blocco["end"].replace("Z", "+00:00"))
        blocchi_occupati.append((b_inizio, b_fine))

    # Trova slot liberi
    slot_disponibili = []
    slot_corrente = inizio_giornata

    while slot_corrente + durata <= fine_giornata:
        slot_fine = slot_corrente + durata

        # Controlla se questo slot si sovrappone a qualche blocco occupato
        libero = True
        for b_inizio, b_fine in blocchi_occupati:
            if slot_corrente < b_fine and slot_fine > b_inizio:
                libero = False
                # Salta al termine del blocco occupato
                slot_corrente = b_fine
                break

        if libero:
            slot_disponibili.append((
                slot_corrente.strftime("%H:%M"),
                slot_fine.strftime("%H:%M")
            ))
            slot_corrente += durata

    return slot_disponibili


def cancella_evento(service, event_id):
    """Cancella un evento dal calendario."""
    service.events().delete(
        calendarId=CALENDAR_ID,
        eventId=event_id
    ).execute()
    print(f"🗑️ Evento {event_id} cancellato.")


# ============================================================
# DEMO: simulazione di un flusso da assistente WhatsApp
# ============================================================
if __name__ == "__main__":

    # Verifica che il file credentials esista
    if not Path(CREDENTIALS_FILE).exists():
        print("❌ File credentials.json non trovato!")
        print("   Scaricalo dalla Google Cloud Console (vedi istruzioni)")
        sys.exit(1)

    if CALENDAR_ID == "TUA_EMAIL@gmail.com":
        print("❌ Modifica CALENDAR_ID con la tua email o il tuo calendar ID")
        sys.exit(1)

    print("🔌 Connessione a Google Calendar...")
    service = get_calendar_service()
    print("✅ Connesso!\n")

    # 1. Mostra eventi di oggi
    print("=" * 50)
    print("1. EVENTI DI OGGI")
    print("=" * 50)
    lista_eventi_oggi(service)
    print()

    # 2. Trova slot liberi per domani
    print("=" * 50)
    print("2. SLOT LIBERI DOMANI (30 min)")
    print("=" * 50)
    domani = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
    slot = slot_liberi(service, domani, durata_minuti=30)

    if slot:
        print(f"📅 {len(slot)} slot disponibili domani ({domani}):")
        for i, (inizio, fine) in enumerate(slot[:8]):  # mostra max 8
            print(f"   {i+1}. {inizio} - {fine}")
        if len(slot) > 8:
            print(f"   ... e altri {len(slot) - 8} slot")
    else:
        print("❌ Nessuno slot libero domani!")
    print()

    # 3. Crea un appuntamento di prova
    print("=" * 50)
    print("3. CREO APPUNTAMENTO DI PROVA")
    print("=" * 50)

    if slot:
        primo_slot = slot[0]
        evento = crea_appuntamento(
            service,
            titolo="🦷 Pulizia dentale - Mario Rossi",
            data=domani,
            ora_inizio=primo_slot[0],
            ora_fine=primo_slot[1],
            descrizione="Prenotato via WhatsApp Bot\nTel: +39 333 1234567"
        )
        print()

        # 4. Verifica che lo slot non è più disponibile
        print("=" * 50)
        print("4. VERIFICA: SLOT AGGIORNATI DOPO PRENOTAZIONE")
        print("=" * 50)
        slot_dopo = slot_liberi(service, domani, durata_minuti=30)
        print(f"📅 Slot disponibili ora: {len(slot_dopo)} (prima erano {len(slot)})")
        print()

        # 5. Cancella l'evento di prova
        print("=" * 50)
        print("5. CANCELLO EVENTO DI PROVA")
        print("=" * 50)
        cancella_evento(service, evento["id"])
    else:
        print("⚠️ Nessuno slot disponibile, salto la creazione appuntamento")

    print()
    print("🎉 Demo completata! Il tuo calendario è connesso e funzionante.")
    print()
    print("Prossimi passi:")
    print("   1. Integra con WhatsApp Business API")
    print("   2. Aggiungi LLM per capire le richieste in linguaggio naturale")
    print("   3. Costruisci la dashboard web per il professionista")