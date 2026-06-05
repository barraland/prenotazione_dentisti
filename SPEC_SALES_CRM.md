# Sales CRM AI-First, WhatsApp-Native — Specifiche Tecniche

## 1. Vision e Contesto

### Cosa è
Un CRM leggero per professionisti indipendenti che vendono servizi/prodotti e gestiscono i propri deal. AI-first: l'intelligenza artificiale non è un add-on, è il core del prodotto. WhatsApp-native: le conversazioni WhatsApp sono una fonte dati primaria, non un'integrazione secondaria.

### Per chi è
Professionisti che:
- Lavorano da soli o in team molto piccoli (1-5 persone)
- Vendono servizi o prodotti di valore medio-alto (non e-commerce)
- Gestiscono 10-200 contatti/lead attivi contemporaneamente
- Usano WhatsApp come canale di comunicazione principale con i lead/clienti
- NON hanno un CRM aziendale imposto dall'azienda
- Comprano i propri tool

Esempi: agente immobiliare indipendente, consulente, freelancer premium, broker assicurativo, piccolo imprenditore, sales freelancer.

### Cosa NON è
- Non è Salesforce. Non ha forecasting enterprise, territory management, lead scoring con ML su milioni di record
- Non è un tool di marketing automation (no email blast, no landing page builder)
- Non è un tool di project management post-vendita
- Non è un chatbot che parla ai clienti per conto dell'utente (l'AI assiste l'UTENTE, non parla al CLIENTE)

---

## 2. Architettura Generale

### Stack Raccomandato
- **Backend**: Python + FastAPI
- **Database**: PostgreSQL (produzione), SQLite (sviluppo)
- **ORM**: SQLAlchemy
- **Frontend**: Web app con Jinja2 + HTMX + Bootstrap 5 (MVP), oppure React/Vue per versione più interattiva
- **LLM**: OpenAI API (gpt-5-mini come default, configurabile)
- **WhatsApp**: WhatsApp Cloud API (Meta)
- **Calendar**: Google Calendar API
- **Email**: Gmail API / IMAP generico (fase 2)
- **Auth**: Session-based per MVP, poi OAuth2
- **Task scheduling**: APScheduler o Celery
- **Deploy**: Docker, hostabile su qualsiasi VPS

### Principi Architetturali
1. **Multi-tenant**: ogni utente vede solo i suoi dati. Il sistema supporta N utenti indipendenti
2. **API-first**: tutto il backend espone REST API con Fast API. Il frontend è un consumer delle API. Questo permette future app mobile senza riscrivere il backend
3. **LLM come utility**: le chiamate LLM sono centralizzate in un servizio dedicato. Il modello è configurabile. Nessuna business logic dipende da un provider specifico
4. **Event-driven dove possibile**: le azioni dell'utente (nuova nota, nuovo messaggio, deal spostato) generano eventi. I moduli AI reagiscono agli eventi in modo asincrono
5. **Offline-first per i dati**: il sistema deve funzionare anche se l'LLM è down. L'AI arricchisce, non sostituisce

---

## 3. Data Model

### 3.1 User (utente del CRM)
```
User
├── id: UUID
├── email: string (unique, login)
├── password_hash: string
├── nome: string
├── cognome: string
├── timezone: string (default "Europe/Rome")
├── lingua: string (default "it")
├── piano: enum (free, pro, team)
├── whatsapp_phone: string (nullable, il numero WhatsApp dell'utente)
├── google_calendar_token: JSON (nullable, OAuth token)
├── gmail_token: JSON (nullable, OAuth token)
├── settings: JSON (preferenze varie)
├── created_at: datetime
├── updated_at: datetime
```

### 3.2 Contact (un lead, cliente, o contatto generico)
```
Contact
├── id: UUID
├── user_id: UUID (FK → User)  -- owner del contatto
├── nome: string
├── cognome: string
├── email: string (nullable)
├── telefono: string (nullable, formato E.164)
├── whatsapp: string (nullable, formato E.164)
├── azienda: string (nullable)
├── ruolo: string (nullable)
├── fonte: string (nullable) -- "LinkedIn", "Evento X", "Referral da Y", "WhatsApp", "Web"
├── note_statiche: text (nullable) -- note manuali che non cambiano (es. "Amico di Marco")
├── tags: JSON (array di stringhe) -- tag manuali + tag generati da AI
├── ai_tags: JSON (array di stringhe) -- tag generati automaticamente dall'AI
├── ai_summary: text (nullable) -- riassunto AI della relazione (aggiornato periodicamente)
├── ultimo_contatto: datetime (nullable) -- calcolato automaticamente dall'ultima interazione
├── prossimo_followup: datetime (nullable) -- reminder impostato dall'utente o suggerito dall'AI
├── relationship_score: integer (0-100, nullable) -- calcolato dall'AI
├── custom_fields: JSON (nullable) -- campi personalizzati dall'utente
├── created_at: datetime
├── updated_at: datetime

Indici: (user_id), (user_id, ultimo_contatto), (user_id, prossimo_followup)
```

### 3.3 Deal (un'opportunità di vendita)
```
Deal
├── id: UUID
├── user_id: UUID (FK → User)
├── contact_id: UUID (FK → Contact)
├── titolo: string -- "Consulenza Q3 per AcmeCorp"
├── valore: decimal (nullable) -- valore monetario stimato
├── valuta: string (default "EUR")
├── stage: enum -- vedi sotto
├── probabilita: integer (0-100, nullable) -- probabilità di chiusura
├── data_chiusura_prevista: date (nullable)
├── data_chiusura_effettiva: date (nullable)
├── motivo_perso: string (nullable) -- se perso, perché
├── note: text (nullable)
├── ai_summary: text (nullable) -- riassunto AI dello stato del deal
├── created_at: datetime
├── updated_at: datetime
├── closed_at: datetime (nullable)

Stage enum:
  - lead_freddo      -- "So che esiste, non l'ho ancora contattato"
  - contattato        -- "L'ho contattato, aspetto risposta"
  - in_conversazione  -- "Stiamo parlando, c'è interesse"
  - proposta_inviata  -- "Ho mandato proposta/preventivo"
  - negoziazione      -- "Stiamo negoziando termini/prezzo"
  - chiuso_vinto      -- "Ha comprato"
  - chiuso_perso      -- "Non ha comprato"

Nota: gli stage devono essere PERSONALIZZABILI dall'utente
(aggiungere, rinominare, riordinare). I default sopra sono un punto di partenza.

Indici: (user_id, stage), (user_id, contact_id)
```

### 3.4 Interaction (ogni interazione con un contatto)
```
Interaction
├── id: UUID
├── user_id: UUID (FK → User)
├── contact_id: UUID (FK → Contact)
├── deal_id: UUID (FK → Deal, nullable) -- se collegata a un deal specifico
├── tipo: enum
│     - whatsapp_in      -- messaggio WhatsApp ricevuto
│     - whatsapp_out     -- messaggio WhatsApp inviato
│     - email_in         -- email ricevuta
│     - email_out        -- email inviata
│     - chiamata         -- telefonata (loggata manualmente)
│     - meeting          -- meeting avvenuto
│     - nota             -- nota manuale dell'utente
│     - altro            -- qualsiasi altra cosa
├── contenuto: text -- il testo del messaggio, della nota, o descrizione
├── contenuto_truncated: text -- versione troncata a 500 char per display rapido
├── ai_summary: text (nullable) -- riassunto AI di questa interazione (per interazioni lunghe)
├── ai_sentiment: enum (positivo, neutro, negativo, nullable)
├── ai_action_items: JSON (nullable) -- azioni da fare estratte dall'AI
├── metadata: JSON (nullable) -- dati extra (es. message_id WhatsApp, email headers)
├── created_at: datetime

Indici: (user_id, contact_id, created_at), (user_id, created_at)
```

### 3.5 Reminder
```
Reminder
├── id: UUID
├── user_id: UUID (FK → User)
├── contact_id: UUID (FK → Contact, nullable)
├── deal_id: UUID (FK → Deal, nullable)
├── tipo: enum
│     - followup           -- "Risenti questa persona"
│     - scadenza           -- "Il deal scade tra X giorni"
│     - personalizzato     -- reminder custom
│     - ai_suggerito       -- suggerito dall'AI
├── messaggio: text
├── quando: datetime
├── ricorrente: boolean (default false)
├── intervallo_giorni: integer (nullable) -- se ricorrente, ogni quanti giorni
├── completato: boolean (default false)
├── completato_at: datetime (nullable)
├── canale_notifica: enum (in_app, whatsapp, email) -- come notificare
├── created_at: datetime
```

### 3.6 Pipeline (configurazione degli stage)
```
Pipeline
├── id: UUID
├── user_id: UUID (FK → User)
├── nome: string -- "Pipeline principale", "Consulenze", "Prodotti"
├── stages: JSON -- [{nome: "Lead", ordine: 1, colore: "#ccc"}, ...]
├── is_default: boolean
├── created_at: datetime
```

### 3.7 DailyDigest (report giornaliero generato dall'AI)
```
DailyDigest
├── id: UUID
├── user_id: UUID (FK → User)
├── data: date
├── contenuto: text -- il digest generato dall'AI (markdown)
├── metriche: JSON -- {deal_attivi: 12, followup_scaduti: 3, ...}
├── created_at: datetime
```

### 3.8 WhatsAppConversation (sync WhatsApp)
```
WhatsAppConversation
├── id: UUID
├── user_id: UUID (FK → User)
├── contact_id: UUID (FK → Contact, nullable) -- match con contatto esistente
├── wa_chat_id: string -- identificativo della chat WhatsApp
├── wa_contact_phone: string
├── wa_contact_name: string (nullable) -- nome come appare su WhatsApp
├── ultimo_messaggio: datetime
├── sync_status: enum (active, paused, archived)
├── created_at: datetime
```

---

## 4. Funzionalità Core (MVP)

### 4.1 Gestione Contatti

**CRUD contatti:**
- Creare, leggere, modificare, eliminare contatti
- Ogni contatto ha campi standard + campi custom (JSON flessibile)
- Import da CSV
- Import da WhatsApp (il sistema legge le conversazioni e crea contatti automaticamente)
- Deduplicazione: se un contatto con lo stesso numero di telefono esiste già, suggerisci merge

**Vista contatto singolo:**
- Tutti i dati del contatto
- Timeline di TUTTE le interazioni (WhatsApp, email, note, meeting, chiamate) in ordine cronologico
- Deal collegati
- Reminder attivi
- AI summary: un paragrafo che riassume la relazione ("Marco è un potenziale cliente per consulenza gestionale. L'hai contattato il 15 gen via WhatsApp, ha mostrato interesse ma ha chiesto di risentirvi dopo le ferie. Ultimo contatto: 2 feb.")
- AI tags: tag generati automaticamente dal contenuto delle conversazioni

**Vista lista contatti:**
- Lista con filtri: per tag, per data ultimo contatto, per fonte, per deal stage
- Ordinamento: per ultimo contatto (chi non sento da più tempo in cima), per nome, per valore deal
- Ricerca full-text su nome, azienda, note, contenuto interazioni
- Vista "Chi sto trascurando": contatti ordinati per ultimo_contatto ASC, con evidenza visiva (verde/giallo/rosso) basata su quanto tempo è passato

### 4.2 Pipeline / Deal Management

**Board Kanban:**
- Visualizzazione a colonne dei deal, una colonna per stage
- Drag & drop per spostare deal tra stage
- Ogni card mostra: nome contatto, titolo deal, valore, giorni nello stage corrente
- Colore/badge se il deal è "stale" (fermo nello stesso stage da troppo tempo)

**CRUD deal:**
- Creare deal collegato a un contatto
- Modificare stage, valore, probabilità, data chiusura prevista
- Chiudere come vinto o perso (con motivo)
- Riaprire un deal chiuso

**Metriche pipeline (semplici, non enterprise):**
- Valore totale pipeline per stage
- Numero deal per stage
- Conversion rate tra stage (quanti passano da Contattato → Proposta, ecc.)
- Deal fermi da troppo tempo (stale deals)
- Win rate: % deal chiusi vinti vs totali chiusi

### 4.3 Interazioni e Note

**Logging manuale:**
- Bottone "Aggiungi nota" su ogni contatto → testo libero
- Bottone "Log chiamata" → durata + note
- Bottone "Log meeting" → data + note
- Ogni interazione viene timestampata e collegata al contatto + eventuale deal

**Logging automatico da WhatsApp:**
- I messaggi WhatsApp (inviati e ricevuti) vengono automaticamente salvati come Interaction
- Match automatico con contatto esistente (per numero telefono)
- Se non esiste un contatto con quel numero → crea contatto con nome da WhatsApp e flag "da completare"

**Logging automatico da Email (fase 2):**
- Collegamento Gmail/IMAP
- Le email inviate/ricevute a/da contatti noti vengono salvate come Interaction
- Match per indirizzo email

**Logging automatico da Calendar (fase 2):**
- Meeting dal Google Calendar con partecipanti che matchano contatti noti → interazione "meeting" automatica

### 4.4 WhatsApp Integration

**Ricezione messaggi:**
- Webhook che riceve messaggi WhatsApp in ingresso
- Salva come Interaction (whatsapp_in)
- Match con contatto esistente o crea nuovo contatto
- Notifica in-app: "Nuovo messaggio da Marco Rossi"

**Invio messaggi (fase 2):**
- Dall'interno del CRM, l'utente può inviare messaggi WhatsApp a un contatto
- L'utente scrive il messaggio (o usa un suggerimento AI) e il sistema lo invia via API
- Il messaggio inviato viene salvato come Interaction (whatsapp_out)

**Nota importante sulla privacy:**
- Il sistema NON legge conversazioni WhatsApp preesistenti (non è tecnicamente possibile via Cloud API senza che il cliente scriva per primo)
- I messaggi vengono catturati solo DOPO che l'integrazione è attiva
- L'utente deve essere informato chiaramente di cosa viene tracciato

### 4.5 Reminder e Follow-up

**Reminder manuali:**
- L'utente può impostare un reminder su qualsiasi contatto o deal: "Ricordami di sentire Marco il 15 marzo"
- Reminder ricorrenti: "Ricordami di sentire Marco ogni 2 settimane"
- Notifica via: in-app (sempre), email (opzionale), WhatsApp all'utente (opzionale)

**Reminder automatici (AI):**
- Il sistema analizza periodicamente (1 volta al giorno) i contatti dell'utente
- Genera suggerimenti: "Non senti Laura da 23 giorni. L'ultima volta hai parlato di [X]. Vuoi ricontattarla?"
- I suggerimenti appaiono nella dashboard e nel daily digest
- L'utente può: accettare (crea reminder), posticipare, ignorare, o snooze

**Follow-up su deal:**
- Se un deal è in stage "proposta_inviata" da più di N giorni (configurabile, default 7) → reminder automatico
- Se un deal è in stage "contattato" da più di N giorni → reminder automatico
- Soglie configurabili per stage

---

## 5. Funzionalità AI

### 5.1 Principi AI

1. **L'AI non parla MAI al cliente finale.** L'AI assiste l'utente. Il testo generato dall'AI viene sempre mostrato all'utente che decide se/come usarlo
2. **L'AI arricchisce, non sostituisce.** Se l'AI è down, il CRM funziona comunque come un CRM normale
3. **Trasparenza:** ogni output AI è chiaramente marcato come "generato da AI". L'utente vede sempre cosa ha generato l'AI vs cosa ha scritto lui
4. **Costi contenuti:** usare modelli piccoli e veloci (gpt-4o-mini o equivalente). Le operazioni AI sono asincrone dove possibile (non bloccano la UI)

### 5.2 Contact AI Summary

**Trigger:** quando l'utente apre la scheda di un contatto, o periodicamente (1 volta al giorno per contatti attivi).

**Input al LLM:**
- Nome e dati del contatto
- Ultime N interazioni (max 20, troncate a 500 char ciascuna)
- Deal collegati e il loro stato
- Note statiche

**Output:**
- Un paragrafo (3-5 frasi) che riassume: chi è questa persona, lo stato della relazione, cosa è successo di recente, cosa è rimasto in sospeso
- Lista di action item suggeriti (0-3)

**Prompt template (esempio):**
```
Sei un assistente CRM. Dato il seguente contatto e la storia delle interazioni,
genera:
1. Un riassunto di 3-5 frasi della relazione e dello stato attuale
2. 0-3 azioni suggerite (follow-up, cose da ricordare, prossimi passi)

Contatto: {nome} {cognome}, {azienda}, {ruolo}
Note statiche: {note_statiche}
Deal attivi: {lista deal con stage e valore}

Ultime interazioni (dalla più recente):
{lista interazioni con data, tipo, contenuto}

Rispondi in {lingua_utente}. Sii conciso e pratico.
```

### 5.3 AI Daily Digest

**Trigger:** job schedulato, 1 volta al giorno (mattina, orario configurabile per timezone utente).

**Genera un report che contiene:**
1. **Oggi hai:** N meeting in calendario, N follow-up scaduti, N deal da muovere
2. **Chi dovresti sentire:** top 3-5 contatti che non senti da troppo tempo, con contesto ("Laura - non la senti da 18 giorni, l'ultima volta avete parlato del budget Q2")
3. **Deal a rischio:** deal fermi da troppo tempo o con scadenza vicina
4. **Messaggi da rispondere:** messaggi WhatsApp/email ricevuti a cui l'utente non ha ancora risposto

**Delivery:** in-app (sezione dashboard) + opzionalmente via email o WhatsApp all'utente.

### 5.4 AI Message Drafter

**Trigger:** l'utente clicca "Suggerisci messaggio" su un contatto.

**Input al LLM:**
- Contesto del contatto (summary, ultime interazioni)
- Tipo di messaggio richiesto: follow-up, primo contatto, ringraziamento, reminder, proposta
- Canale: WhatsApp (breve, informale) vs Email (più formale)

**Output:**
- 1-2 bozze di messaggio, che l'utente può editare e poi inviare (o copiare)
- Il messaggio NON viene mai inviato automaticamente

### 5.5 AI Auto-Tagging

**Trigger:** asincrono, quando viene salvata una nuova interazione.

**Input al LLM:**
- Contenuto dell'interazione
- Tag esistenti del contatto

**Output:**
- 0-5 tag suggeriti (es. "budget discusso", "decisore", "urgente", "competitor menzionato", "obiezione prezzo")
- I tag vengono salvati in ai_tags del contatto, separati dai tag manuali

### 5.6 AI Interaction Analysis

**Trigger:** asincrono, dopo ogni nuova interazione.

**Input al LLM:**
- Contenuto dell'interazione

**Output:**
- sentiment: positivo / neutro / negativo
- action_items: lista di azioni da fare estratte dal testo (es. "Mandare preventivo entro venerdì", "Verificare disponibilità sala")
- Gli action item vengono suggeriti all'utente come possibili reminder

### 5.7 AI Search (Fase 2)

**L'utente può fare domande in linguaggio naturale:**
- "Chi conosco che lavora nel settore immobiliare?"
- "Con chi ho parlato di budget sopra i 50K?"
- "Quali deal ho perso il mese scorso e perché?"

**Implementazione:**
- L'LLM traduce la domanda in query SQL/filtri
- Esegue la query
- Presenta i risultati in linguaggio naturale

---

## 6. Dashboard

### 6.1 Homepage / Dashboard principale

La prima cosa che l'utente vede quando apre il CRM.

**Sezioni:**

1. **Daily Digest AI** (generato la mattina, cachato)
   - Riassunto della giornata
   - Chi ricontattare
   - Deal a rischio

2. **Azioni rapide**
   - Messaggi WhatsApp non letti / non risposti
   - Reminder scaduti o in scadenza oggi
   - Follow-up suggeriti dall'AI

3. **Pipeline snapshot**
   - Mini board kanban o barra con numero deal e valore per stage
   - Link alla vista pipeline completa

4. **Attività recente**
   - Stream delle ultime interazioni (come un feed)
   - "Ieri: 3 messaggi WhatsApp, 1 meeting, 2 note aggiunte"

### 6.2 Metriche (pagina dedicata)

- Deal chiusi (vinti/persi) per mese
- Valore totale chiuso per mese
- Tempo medio per stage (quanto ci mette un deal a passare da Contattato a Proposta, ecc.)
- Conversion funnel: quanti lead → quanti contattati → quanti proposte → quanti chiusi
- Contatti attivi vs dormienti (non sentiti da 30+ giorni)

---

## 7. Notifiche

### 7.1 Canali di notifica
- **In-app**: sempre attive, badge/toast nella UI
- **Email**: opzionale, configurabile per tipo di notifica
- **WhatsApp all'utente**: opzionale, il sistema manda un messaggio WhatsApp all'utente stesso (non al cliente)

### 7.2 Tipi di notifica
| Evento | Default | Configurabile |
|--------|---------|---------------|
| Nuovo messaggio WhatsApp ricevuto | In-app | Email, WhatsApp |
| Reminder scaduto | In-app | Email, WhatsApp |
| Deal fermo da troppo tempo | In-app | Email |
| Daily digest pronto | In-app + Email | WhatsApp |
| AI suggerisce follow-up | In-app | Email |
| Deal chiuso (vinto) | In-app | - |

---

## 8. API Design

### 8.1 Endpoint principali

```
Auth:
  POST   /api/auth/register
  POST   /api/auth/login
  POST   /api/auth/logout
  GET    /api/auth/me

Contacts:
  GET    /api/contacts                    -- lista (con filtri, paginazione, ordinamento)
  POST   /api/contacts                    -- crea
  GET    /api/contacts/{id}               -- dettaglio
  PUT    /api/contacts/{id}               -- modifica
  DELETE /api/contacts/{id}               -- elimina
  GET    /api/contacts/{id}/interactions   -- tutte le interazioni di un contatto
  GET    /api/contacts/{id}/deals          -- tutti i deal di un contatto
  POST   /api/contacts/{id}/ai-summary     -- rigenera AI summary
  GET    /api/contacts/neglected           -- contatti trascurati (ordinati per ultimo_contatto ASC)

Deals:
  GET    /api/deals                        -- lista (con filtri per stage, contatto, valore)
  POST   /api/deals                        -- crea
  GET    /api/deals/{id}                   -- dettaglio
  PUT    /api/deals/{id}                   -- modifica
  PATCH  /api/deals/{id}/stage             -- cambia stage (per drag&drop)
  GET    /api/deals/pipeline               -- vista pipeline aggregata per stage
  GET    /api/deals/metrics                -- metriche aggregate

Interactions:
  GET    /api/interactions                  -- lista (con filtri per contatto, tipo, data)
  POST   /api/interactions                  -- crea (nota manuale, log chiamata, ecc.)
  GET    /api/interactions/{id}             -- dettaglio

Reminders:
  GET    /api/reminders                     -- lista (filtri: scaduti, oggi, futuri)
  POST   /api/reminders                     -- crea
  PUT    /api/reminders/{id}                -- modifica
  PATCH  /api/reminders/{id}/complete       -- segna come completato
  GET    /api/reminders/due                 -- reminder scaduti o in scadenza oggi

AI:
  POST   /api/ai/contact-summary/{contact_id}  -- genera/rigenera summary per un contatto
  POST   /api/ai/draft-message                  -- genera bozza messaggio
  POST   /api/ai/daily-digest                   -- genera daily digest (normalmente schedulato)
  POST   /api/ai/search                         -- ricerca in linguaggio naturale (fase 2)

WhatsApp:
  POST   /api/whatsapp/webhook              -- webhook per messaggi in arrivo
  GET    /api/whatsapp/webhook              -- verifica webhook (richiesto da Meta)
  POST   /api/whatsapp/send                 -- invia messaggio (fase 2)

Pipeline:
  GET    /api/pipelines                     -- lista pipeline dell'utente
  POST   /api/pipelines                     -- crea pipeline custom
  PUT    /api/pipelines/{id}                -- modifica (stage, ordine, colori)

Dashboard:
  GET    /api/dashboard                     -- dati aggregati per la homepage
  GET    /api/dashboard/digest              -- ultimo daily digest

Import:
  POST   /api/import/csv                    -- import contatti da CSV
  POST   /api/import/whatsapp               -- trigger import da conversazioni WhatsApp

Settings:
  GET    /api/settings                      -- preferenze utente
  PUT    /api/settings                      -- aggiorna preferenze
  POST   /api/settings/whatsapp-connect     -- configura integrazione WhatsApp
  POST   /api/settings/google-connect       -- configura Google Calendar/Gmail
```

### 8.2 Paginazione e Filtri
Tutte le liste supportano:
- `page` e `per_page` (default 20, max 100)
- `sort_by` e `sort_order` (asc/desc)
- Filtri specifici per risorsa passati come query params

### 8.3 Formato risposte
```json
{
  "data": { ... },           // oggetto singolo o array
  "meta": {
    "page": 1,
    "per_page": 20,
    "total": 150,
    "total_pages": 8
  },
  "ai": {                    // presente solo se c'è contenuto AI
    "summary": "...",
    "suggestions": [...]
  }
}
```

---

## 9. Flussi Utente Principali

### 9.1 Onboarding
1. Utente si registra (email + password)
2. Wizard di setup:
   a. "Come ti chiami e cosa vendi?" (nome, tipo di business)
   b. "Collega WhatsApp" (opzionale, può farlo dopo)
   c. "Collega Google Calendar" (opzionale)
   d. "Importa contatti" (CSV, o manuale, o "lo faccio dopo")
3. Dashboard vuota con CTA chiare: "Aggiungi il tuo primo contatto" / "Collega WhatsApp"

### 9.2 Flusso quotidiano tipico
1. Utente apre il CRM la mattina
2. Vede il Daily Digest: "Oggi hai 2 call. Dovresti risentire Laura (18 giorni) e Marco (12 giorni). Il deal AcmeCorp è fermo da 10 giorni in Proposta."
3. Clicca su Laura → vede timeline, AI summary, ultimo messaggio WhatsApp
4. Clicca "Suggerisci messaggio" → AI genera "Ciao Laura, come stai? Volevo sapere se hai avuto modo di valutare la proposta che ti avevo mandato..."
5. Modifica il testo → copia su WhatsApp (o invia dal CRM se integrazione attiva)
6. Torna alla dashboard → segna il reminder di Laura come completato
7. Riceve un messaggio WhatsApp da un nuovo numero → il sistema crea un contatto e notifica "Nuovo contatto: +39 333..."
8. Apre il contatto → completa le info → lo collega a un deal

### 9.3 Gestione deal
1. Utente crea deal: "Consulenza per AcmeCorp", €15.000, stage "Lead freddo"
2. Contatta il lead → sposta a "Contattato"
3. Dopo una call positiva → sposta a "In conversazione"
4. Manda proposta → sposta a "Proposta inviata"
5. Dopo 7 giorni senza risposta → riceve notifica "Deal AcmeCorp fermo da 7 giorni. Vuoi fare follow-up?"
6. Chiude il deal → seleziona "Chiuso vinto" o "Chiuso perso" + motivo

### 9.4 Messaggio WhatsApp in arrivo
1. Webhook riceve messaggio
2. Sistema cerca contatto per numero di telefono
3. Se trovato: salva come Interaction, aggiorna ultimo_contatto
4. Se non trovato: crea contatto con nome da WhatsApp, flag "da completare"
5. Trigger AI asincrono: analizza sentiment, estrai action items
6. Se ci sono action items → crea suggerimenti di reminder
7. Notifica in-app all'utente

---

## 10. Sicurezza e Privacy

1. **Tutti i dati sono dell'utente.** Multi-tenant rigoroso: ogni query filtra per user_id
2. **Messaggi WhatsApp**: il sistema legge solo messaggi ricevuti tramite webhook (non accede a conversazioni preesistenti)
3. **Token OAuth** (Google): criptati at rest, refresh automatico
4. **Rate limiting**: su tutte le API, specialmente quelle AI (per evitare abuso e costi eccessivi)
5. **GDPR**: l'utente può esportare tutti i suoi dati (JSON/CSV) e cancellare il suo account con tutti i dati collegati
6. **Contenuto LLM**: i dati mandati al LLM devono essere minimizzati. Non mandare l'intero database a ogni call. Troncare contenuti lunghi. Non mandare dati sensibili non necessari

---

## 11. Configurazione LLM

### Servizio centralizzato
```python
# Esempio struttura del servizio LLM
class LLMService:
    """Servizio centralizzato per tutte le chiamate LLM.
    Il modello e i parametri sono configurabili."""

    def __init__(self, model="gpt-4o-mini", temperature=0.3):
        self.model = model
        self.temperature = temperature

    async def generate(self, system_prompt: str, user_prompt: str,
                       response_format: dict = None) -> str:
        """Chiamata generica al LLM."""
        pass

    async def generate_contact_summary(self, contact_data: dict,
                                        interactions: list) -> dict:
        """Genera summary per un contatto."""
        pass

    async def generate_daily_digest(self, user_data: dict) -> str:
        """Genera il daily digest."""
        pass

    async def draft_message(self, contact_data: dict,
                            message_type: str, channel: str) -> str:
        """Genera bozza messaggio."""
        pass

    async def analyze_interaction(self, content: str) -> dict:
        """Analizza una interazione: sentiment + action items."""
        pass

    async def auto_tag(self, content: str, existing_tags: list) -> list:
        """Genera tag automatici."""
        pass
```

### Budget LLM per utente
- **Limite giornaliero**: configurabile, default ~50 chiamate LLM/giorno per utente
- **Priorità**: daily digest e contact summary hanno priorità su auto-tagging e drafting
- **Fallback**: se il budget è esaurito, le feature AI si disattivano gracefully (il CRM funziona comunque)

---

## 12. Fasi di Implementazione

### Fase 1 — MVP Core (settimane 1-4)
- [ ] Setup progetto (FastAPI, DB, auth, multi-tenant)
- [ ] CRUD Contatti con campi standard e custom
- [ ] CRUD Deal con pipeline kanban (stage fissi per MVP, customizzabili dopo)
- [ ] CRUD Interazioni (note manuali, log chiamate, log meeting)
- [ ] Timeline interazioni su scheda contatto
- [ ] Vista "contatti trascurati" (ordinamento per ultimo_contatto)
- [ ] Reminder manuali con notifica in-app
- [ ] Dashboard base: contatti recenti, reminder scaduti, pipeline snapshot
- [ ] Import CSV

### Fase 2 — WhatsApp + AI base (settimane 5-8)
- [ ] Webhook WhatsApp: ricezione messaggi, match con contatti, creazione automatica contatti
- [ ] AI Contact Summary: riassunto relazione per contatto
- [ ] AI Daily Digest: report giornaliero
- [ ] AI Auto-tagging su nuove interazioni
- [ ] AI Interaction Analysis (sentiment + action items)
- [ ] Reminder automatici AI ("non senti X da Y giorni")
- [ ] Notifiche email

### Fase 3 — AI avanzato + Integrazioni (settimane 9-12)
- [ ] AI Message Drafter
- [ ] Invio messaggi WhatsApp dal CRM
- [ ] Google Calendar sync (meeting → interazioni automatiche)
- [ ] Pipeline customizzabile (stage personalizzabili)
- [ ] Metriche: conversion funnel, win rate, tempo per stage
- [ ] Notifiche WhatsApp all'utente

### Fase 4 — Polish + Scale (settimane 13+)
- [ ] Gmail sync (email → interazioni)
- [ ] AI Search in linguaggio naturale
- [ ] Mobile-responsive UI (o PWA)
- [ ] Onboarding wizard
- [ ] Export dati (GDPR)
- [ ] Sistema di billing (Stripe)
- [ ] Multi-pipeline
- [ ] Team features (più utenti, contatti condivisi)

---

## 13. Note per l'implementazione

### Cosa fare subito
1. Parti dal data model. Crea le tabelle, le migration, i modelli SQLAlchemy
2. Poi le API CRUD base (contatti, deal, interazioni)
3. Poi la UI base (lista contatti, scheda contatto, board kanban)
4. Poi WhatsApp webhook
5. Poi AI (una feature alla volta, iniziando da contact summary)

### Cosa NON fare
1. Non costruire un sistema di auth complesso. Session-based con cookie è sufficiente per MVP
2. Non costruire un sistema di permessi/ruoli. MVP = single user. Multi-user viene dopo
3. Non ottimizzare le chiamate LLM prematuramente. Prima fai funzionare, poi ottimizza
4. Non costruire un'app mobile. Web responsive è sufficiente per MVP
5. Non costruire integrazioni email/calendar in fase 1. WhatsApp è la priorità

### Pattern architetturali importanti
1. **Tutte le operazioni AI sono asincrone.** L'utente non aspetta che l'AI finisca. L'interazione viene salvata subito, l'AI processa in background, il risultato appare quando pronto
2. **Event system semplice:** quando una nuova Interaction viene creata, un background task si occupa di: aggiornare ultimo_contatto del Contact, triggerare AI analysis, aggiornare AI summary se necessario
3. **Cache aggressiva sui risultati AI:** un contact summary non va rigenerato ad ogni page view. Rigeneralo solo quando ci sono nuove interazioni. Salva il risultato nel campo ai_summary del contatto
4. **Il frontend deve essere veloce per le operazioni base.** Le sezioni AI possono caricarsi dopo (lazy loading). Un utente che vuole solo loggare una nota non deve aspettare l'AI
