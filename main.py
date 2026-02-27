import os
import logging
from datetime import datetime, timedelta
from contextlib import asynccontextmanager

from dotenv import load_dotenv

load_dotenv()

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from database import init_db, SessionLocal, Studio, Servizio, Paziente, Appuntamento, StatoAppuntamento
from routers import webhook, api, dashboard
from services.reminder import controlla_e_invia_reminder

# ---------- Logging ----------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# ---------- Scheduler ----------

scheduler = AsyncIOScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup e shutdown dell'applicazione."""
    # Startup
    logger.info("Avvio applicazione...")
    init_db()
    seed_data()
    scheduler.add_job(controlla_e_invia_reminder, "interval", hours=1, id="reminder_job")
    scheduler.start()
    logger.info("Scheduler reminder avviato (ogni ora)")
    yield
    # Shutdown
    scheduler.shutdown()
    logger.info("Applicazione chiusa")


# ---------- FastAPI App ----------

app = FastAPI(
    title="Assistente WhatsApp AI - Studio Dentistico",
    version="1.0.0",
    lifespan=lifespan,
)

# Static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Routers
app.include_router(webhook.router)
app.include_router(api.router)
app.include_router(dashboard.router)


# ---------- Seed Data ----------

def seed_data():
    """Popola il DB con dati demo se vuoto."""
    db = SessionLocal()
    try:
        if db.query(Studio).first():
            logger.info("DB già popolato, skip seed")
            return

        logger.info("Popolamento dati demo...")

        # Studio
        studio = Studio(
            nome=os.getenv("STUDIO_NOME", "Studio Dentistico Demo"),
            telefono=os.getenv("STUDIO_TELEFONO", "+39 02 1234567"),
            indirizzo="Via Roma 1, Milano",
            orario_apertura="09:00",
            orario_chiusura="18:00",
            giorni_lavorativi="lun,mar,mer,gio,ven",
            durata_slot_default=30,
        )
        db.add(studio)

        # Servizi
        servizi_data = [
            ("Pulizia dentale", 30, 90.0, 180),
            ("Controllo periodico", 20, 50.0, 365),
            ("Otturazione", 45, 120.0, None),
            ("Sbiancamento", 60, 250.0, None),
            ("Estrazione", 30, 150.0, None),
            ("Visita ortodontica", 30, 80.0, 30),
        ]
        servizi = []
        for nome, durata, prezzo, richiamo in servizi_data:
            s = Servizio(
                nome=nome,
                durata_minuti=durata,
                prezzo=prezzo,
                intervallo_richiamo_giorni=richiamo,
            )
            db.add(s)
            servizi.append(s)

        db.flush()

        # Pazienti demo
        pazienti_data = [
            ("Mario", "Rossi", "+393331234567"),
            ("Giulia", "Bianchi", "+393339876543"),
            ("Luca", "Verdi", "+393335551234"),
            ("Anna", "Neri", "+393337778899"),
        ]
        pazienti = []
        for nome, cognome, tel in pazienti_data:
            p = Paziente(nome=nome, cognome=cognome, telefono=tel)
            db.add(p)
            pazienti.append(p)

        db.flush()

        # Appuntamenti demo (futuri e passati)
        oggi = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

        appuntamenti_data = [
            # Passati
            (pazienti[0], servizi[0], oggi - timedelta(days=30, hours=-10)),
            (pazienti[1], servizi[1], oggi - timedelta(days=15, hours=-11)),
            (pazienti[2], servizi[2], oggi - timedelta(days=7, hours=-14)),
            # Oggi
            (pazienti[0], servizi[1], oggi + timedelta(hours=10)),
            (pazienti[3], servizi[0], oggi + timedelta(hours=11, minutes=30)),
            # Futuri
            (pazienti[1], servizi[3], oggi + timedelta(days=1, hours=9, minutes=30)),
            (pazienti[2], servizi[4], oggi + timedelta(days=2, hours=15)),
            (pazienti[0], servizi[5], oggi + timedelta(days=3, hours=10)),
            (pazienti[3], servizi[1], oggi + timedelta(days=5, hours=16, minutes=30)),
        ]

        for paziente, servizio, data_ora in appuntamenti_data:
            stato = StatoAppuntamento.COMPLETATO if data_ora < oggi else StatoAppuntamento.PRENOTATO
            a = Appuntamento(
                paziente_id=paziente.id,
                servizio_id=servizio.id,
                data_ora=data_ora,
                durata_minuti=servizio.durata_minuti,
                stato=stato,
            )
            db.add(a)

        db.commit()
        logger.info("Seed data completato: %d servizi, %d pazienti, %d appuntamenti",
                     len(servizi), len(pazienti), len(appuntamenti_data))

    except Exception as e:
        logger.error("Errore seed data: %s", e)
        db.rollback()
    finally:
        db.close()


# ---------- Entry point ----------

if __name__ == "__main__":
    host = os.getenv("APP_HOST", "0.0.0.0")
    port = int(os.getenv("APP_PORT", "9999"))
    uvicorn.run("main:app", host=host, port=port, reload=True)
