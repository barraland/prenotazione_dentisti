import enum
import os
from datetime import datetime, date

from sqlalchemy import (
    create_engine, Column, Integer, String, Float, DateTime, Date,
    ForeignKey, Enum, Text, Boolean,
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

# Path del DB configurabile via env (utile in Docker per puntare a un volume persistente).
# Default invariato: file dentista.db nella working directory.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./dentista.db")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ---------- Enums ----------

class StatoAppuntamento(str, enum.Enum):
    PRENOTATO = "PRENOTATO"
    CONFERMATO = "CONFERMATO"
    COMPLETATO = "COMPLETATO"
    CANCELLATO = "CANCELLATO"
    NO_SHOW = "NO_SHOW"


class StatoRichiamo(str, enum.Enum):
    DA_INVIARE = "DA_INVIARE"
    INVIATO = "INVIATO"
    PRENOTATO = "PRENOTATO"
    IGNORATO = "IGNORATO"


class DirezioneMessaggio(str, enum.Enum):
    IN = "IN"
    OUT = "OUT"


# ---------- Models ----------

class Studio(Base):
    __tablename__ = "studi"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(200), nullable=False)
    telefono = Column(String(30))
    indirizzo = Column(String(300))
    orario_apertura = Column(String(5), default="09:00")
    orario_chiusura = Column(String(5), default="18:00")
    giorni_lavorativi = Column(String(50), default="lun,mar,mer,gio,ven")
    nome_dottore = Column(String(200), nullable=True)
    durata_slot_default = Column(Integer, default=30)
    max_giorni_prenotazione = Column(Integer, default=14)


class Servizio(Base):
    __tablename__ = "servizi"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(150), nullable=False)
    durata_minuti = Column(Integer, nullable=False, default=30)
    prezzo = Column(Float, default=0.0)
    intervallo_richiamo_giorni = Column(Integer, nullable=True)
    max_giorni_prenotazione = Column(Integer, nullable=True)
    descrizione_triage = Column(Text, nullable=True)

    appuntamenti = relationship("Appuntamento", back_populates="servizio")
    richiami = relationship("Richiamo", back_populates="servizio")


class Paziente(Base):
    __tablename__ = "pazienti"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100), nullable=False)
    cognome = Column(String(100), nullable=False)
    telefono = Column(String(20), unique=True, nullable=False)
    whatsapp_id = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    appuntamenti = relationship("Appuntamento", back_populates="paziente")
    richiami = relationship("Richiamo", back_populates="paziente")
    messaggi = relationship("MessaggioLog", back_populates="paziente")


class Appuntamento(Base):
    __tablename__ = "appuntamenti"

    id = Column(Integer, primary_key=True, index=True)
    paziente_id = Column(Integer, ForeignKey("pazienti.id"), nullable=False)
    servizio_id = Column(Integer, ForeignKey("servizi.id"), nullable=False)
    data_ora = Column(DateTime, nullable=False)
    durata_minuti = Column(Integer, nullable=False, default=30)
    stato = Column(Enum(StatoAppuntamento), default=StatoAppuntamento.PRENOTATO)
    google_event_id = Column(String(200), nullable=True)
    note = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    paziente = relationship("Paziente", back_populates="appuntamenti")
    servizio = relationship("Servizio", back_populates="appuntamenti")


class Richiamo(Base):
    __tablename__ = "richiami"

    id = Column(Integer, primary_key=True, index=True)
    paziente_id = Column(Integer, ForeignKey("pazienti.id"), nullable=False)
    servizio_id = Column(Integer, ForeignKey("servizi.id"), nullable=False)
    data_prevista = Column(Date, nullable=False)
    stato = Column(Enum(StatoRichiamo), default=StatoRichiamo.DA_INVIARE)
    messaggio_inviato_at = Column(DateTime, nullable=True)

    paziente = relationship("Paziente", back_populates="richiami")
    servizio = relationship("Servizio", back_populates="richiami")


class MessaggioLog(Base):
    __tablename__ = "messaggi_log"

    id = Column(Integer, primary_key=True, index=True)
    paziente_id = Column(Integer, ForeignKey("pazienti.id"), nullable=True)
    direzione = Column(Enum(DirezioneMessaggio), nullable=False)
    testo = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    whatsapp_message_id = Column(String(100), nullable=True)

    paziente = relationship("Paziente", back_populates="messaggi")


# ---------- Helpers ----------

def get_db():
    """Dependency per FastAPI: fornisce una sessione DB."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Crea tutte le tabelle."""
    Base.metadata.create_all(bind=engine)
