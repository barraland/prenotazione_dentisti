import logging
from datetime import datetime, timedelta, date

from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from database import (
    get_db, Appuntamento, Paziente, Servizio, Studio, Richiamo,
    StatoAppuntamento, StatoRichiamo,
)
from services.reminder import genera_richiamo
from services import calendar_sync

logger = logging.getLogger(__name__)
router = APIRouter()
templates = Jinja2Templates(directory="templates")


@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, db: Session = Depends(get_db)):
    """Pagina principale: agenda giornaliera e settimanale."""
    oggi = date.today()
    fine_settimana = oggi + timedelta(days=7)

    # Appuntamenti di oggi
    app_oggi = (
        db.query(Appuntamento)
        .filter(
            Appuntamento.data_ora >= datetime.combine(oggi, datetime.min.time()),
            Appuntamento.data_ora < datetime.combine(oggi + timedelta(days=1), datetime.min.time()),
            Appuntamento.stato != StatoAppuntamento.CANCELLATO,
        )
        .order_by(Appuntamento.data_ora)
        .all()
    )

    # Appuntamenti prossimi 7 giorni (escluso oggi)
    app_settimana = (
        db.query(Appuntamento)
        .filter(
            Appuntamento.data_ora >= datetime.combine(oggi + timedelta(days=1), datetime.min.time()),
            Appuntamento.data_ora < datetime.combine(fine_settimana, datetime.min.time()),
            Appuntamento.stato != StatoAppuntamento.CANCELLATO,
        )
        .order_by(Appuntamento.data_ora)
        .all()
    )

    # Contatori
    n_oggi = len(app_oggi)
    n_settimana = len(app_settimana) + n_oggi
    n_richiami = db.query(Richiamo).filter(Richiamo.stato == StatoRichiamo.DA_INVIARE).count()

    studio = db.query(Studio).first()
    stati = [s.value for s in StatoAppuntamento]

    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "studio": studio,
        "app_oggi": app_oggi,
        "app_settimana": app_settimana,
        "n_oggi": n_oggi,
        "n_settimana": n_settimana,
        "n_richiami": n_richiami,
        "stati": stati,
        "oggi": oggi,
    })


@router.get("/pazienti", response_class=HTMLResponse)
async def lista_pazienti(request: Request, q: str = "",
                         db: Session = Depends(get_db)):
    """Lista pazienti con ricerca."""
    query = db.query(Paziente)
    if q:
        filtro = f"%{q}%"
        query = query.filter(
            (Paziente.nome.ilike(filtro))
            | (Paziente.cognome.ilike(filtro))
            | (Paziente.telefono.ilike(filtro))
        )
    pazienti = query.order_by(Paziente.cognome).all()
    studio = db.query(Studio).first()

    return templates.TemplateResponse("pazienti.html", {
        "request": request,
        "studio": studio,
        "pazienti": pazienti,
        "query": q,
    })


@router.get("/pazienti/{paziente_id}", response_class=HTMLResponse)
async def dettaglio_paziente(request: Request, paziente_id: int,
                             db: Session = Depends(get_db)):
    """Dettaglio paziente con storico."""
    paziente = db.query(Paziente).get(paziente_id)
    if not paziente:
        return RedirectResponse(url="/pazienti")

    appuntamenti = (
        db.query(Appuntamento)
        .filter(Appuntamento.paziente_id == paziente_id)
        .order_by(Appuntamento.data_ora.desc())
        .all()
    )

    richiami = (
        db.query(Richiamo)
        .filter(Richiamo.paziente_id == paziente_id)
        .order_by(Richiamo.data_prevista.desc())
        .all()
    )

    studio = db.query(Studio).first()
    stati = [s.value for s in StatoAppuntamento]

    return templates.TemplateResponse("pazienti.html", {
        "request": request,
        "studio": studio,
        "pazienti": [],
        "paziente": paziente,
        "appuntamenti": appuntamenti,
        "richiami": richiami,
        "stati": stati,
        "query": "",
        "dettaglio": True,
    })


@router.get("/impostazioni", response_class=HTMLResponse)
async def impostazioni(request: Request, db: Session = Depends(get_db)):
    """Pagina configurazione studio."""
    studio = db.query(Studio).first()
    servizi = db.query(Servizio).order_by(Servizio.nome).all()

    return templates.TemplateResponse("impostazioni.html", {
        "request": request,
        "studio": studio,
        "servizi": servizi,
    })


# ---------- Form POST endpoints ----------

@router.post("/appuntamenti/{appuntamento_id}/stato")
async def cambia_stato_appuntamento(
    appuntamento_id: int,
    stato: str = Form(...),
    db: Session = Depends(get_db),
):
    """Cambia stato appuntamento (da form dashboard)."""
    appuntamento = db.query(Appuntamento).get(appuntamento_id)
    if appuntamento:
        vecchio_stato = appuntamento.stato
        appuntamento.stato = StatoAppuntamento(stato)
        db.commit()

        if appuntamento.stato == StatoAppuntamento.COMPLETATO and vecchio_stato != StatoAppuntamento.COMPLETATO:
            genera_richiamo(db, appuntamento)

        if appuntamento.stato == StatoAppuntamento.CANCELLATO and appuntamento.google_event_id:
            calendar_sync.cancella_evento(appuntamento.google_event_id)

    return RedirectResponse(url="/", status_code=303)


@router.post("/impostazioni")
async def salva_impostazioni(
    nome: str = Form(...),
    telefono: str = Form(""),
    indirizzo: str = Form(""),
    orario_apertura: str = Form("09:00"),
    orario_chiusura: str = Form("18:00"),
    giorni_lavorativi: str = Form("lun,mar,mer,gio,ven"),
    durata_slot_default: int = Form(30),
    db: Session = Depends(get_db),
):
    """Salva configurazione studio."""
    studio = db.query(Studio).first()
    if studio:
        studio.nome = nome
        studio.telefono = telefono
        studio.indirizzo = indirizzo
        studio.orario_apertura = orario_apertura
        studio.orario_chiusura = orario_chiusura
        studio.giorni_lavorativi = giorni_lavorativi
        studio.durata_slot_default = durata_slot_default
        db.commit()

    return RedirectResponse(url="/impostazioni", status_code=303)


@router.post("/servizi")
async def crea_o_aggiorna_servizio(
    nome: str = Form(...),
    durata_minuti: int = Form(30),
    prezzo: float = Form(0.0),
    intervallo_richiamo_giorni: int = Form(None),
    servizio_id: int = Form(None),
    db: Session = Depends(get_db),
):
    """Crea o aggiorna un servizio."""
    if servizio_id:
        servizio = db.query(Servizio).get(servizio_id)
        if servizio:
            servizio.nome = nome
            servizio.durata_minuti = durata_minuti
            servizio.prezzo = prezzo
            servizio.intervallo_richiamo_giorni = intervallo_richiamo_giorni or None
    else:
        servizio = Servizio(
            nome=nome,
            durata_minuti=durata_minuti,
            prezzo=prezzo,
            intervallo_richiamo_giorni=intervallo_richiamo_giorni or None,
        )
        db.add(servizio)

    db.commit()
    return RedirectResponse(url="/impostazioni", status_code=303)


@router.post("/servizi/{servizio_id}/elimina")
async def elimina_servizio(servizio_id: int, db: Session = Depends(get_db)):
    """Elimina un servizio."""
    servizio = db.query(Servizio).get(servizio_id)
    if servizio:
        db.delete(servizio)
        db.commit()

    return RedirectResponse(url="/impostazioni", status_code=303)
