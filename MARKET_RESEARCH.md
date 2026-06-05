# Market Research: AI Receptionist su WhatsApp per Piccole Attività

Data: Marzo 2026

---

## 1. Il Prodotto

### Cosa è
Un receptionist virtuale AI su WhatsApp per piccole attività che lavorano su appuntamento. Il cliente finale scrive su WhatsApp, l'AI risponde, prenota, conferma, ricorda, gestisce cancellazioni e spostamenti. Il titolare configura servizi, orari e regole — il resto è automatico.

### Cosa NON è
- Non è un gestionale completo (no fatture, no magazzino, no contabilità)
- Non è un marketplace (non è Treatwell/Fresha dove il cliente cerca il salone)
- Non è un sistema di pagamento (il cliente paga quando arriva)
- Non è un chatbot generico (è specializzato per booking su appuntamento)
- Non è un CRM (non gestisce pipeline vendita, deal, relazioni complesse)

### Per chi è
Qualsiasi piccola attività che:
- Lavora su appuntamento
- Riceve richieste via WhatsApp
- Non ha un receptionist dedicato (il titolare risponde quando può)
- Perde clienti perché non riesce a rispondere in tempo

Esempi: barbiere, parrucchiera, estetista, personal trainer, fisioterapista, dentista (studio piccolo), psicologo, tatuatore, nutrizionista, fotografo, tutor/ripetizioni, dog groomer, meccanico.

### Il processo (universale e banale)
```
Cliente scrive su WhatsApp: "Ciao, vorrei un appuntamento"
AI: "Ciao! Per quale servizio? Taglio (€20, 30min), Barba (€15, 20min), Taglio+Barba (€30, 45min)"
Cliente: "Taglio, mercoledì pomeriggio"
AI: "Mercoledì ho disponibile alle 15:00 o alle 16:30. Quale preferisci?"
Cliente: "15"
AI: "Perfetto! Appuntamento confermato: Taglio, mercoledì 5 marzo alle 15:00.
     📍 Via Roma 15, Milano. Ti mando un promemoria domani!"

[Giorno prima]
AI: "Ciao! Ti ricordo l'appuntamento domani alle 15:00 per Taglio.
     📍 Via Roma 15, Milano. Confermi? Rispondi SI o NO."
```

Questo flusso è identico per barbiere, dentista, trainer, estetista. Cambia solo il nome del servizio. Un bambino potrebbe disegnare questo processo — non serve expertise di dominio.

### Perché questa idea e non un CRM / altro
- **Processo banale e universale**: non serve conoscere il dominio. Il booking è uguale ovunque
- **L'80% del codice è già scritto**: il prototipo per barbieri/dentisti funziona
- **L'AI parla al cliente ma su un task semplice**: pochi scenari, rischio errore basso
- **Testabile facilmente**: vai dal barbiere sotto casa e glielo fai provare
- **Vendita via ads**: il target (piccole attività) è su Facebook/Instagram, raggiungibile senza vendita diretta
- Un CRM sales richiederebbe forte expertise di dominio che non abbiamo, scenari conversazionali infiniti, e un target difficile da raggiungere via ads

---

## 2. Perché Adesso

### Cosa è cambiato negli ultimi 2 anni

| Prima (2022) | Adesso (2025-2026) |
|---|---|
| LLM non abbastanza bravi per conversazioni naturali | GPT-4o-mini gestisce conversazioni di booking in modo affidabile |
| Costo LLM proibitivo per uso massivo | $0.15/M token input → una conversazione costa €0.001 |
| WhatsApp Cloud API chiusa / complessa | API aperta e accessibile anche ai piccoli sviluppatori |
| AI coding lento e costoso | Claude Code permette di iterare a velocità 10x |
| I chatbot sembravano robot | LLM conversano in modo naturale, multi-lingua, gestiscono edge case |

### La finestra temporale
- **Troppo presto** (2022): la tecnologia non era pronta
- **Adesso** (2025-2026): tecnologia pronta, mercato nascente, pochi competitor
- **Troppo tardi** (2028+): mercato saturo, i big player (Calendly, Fresha) avranno integrato AI

### Il mercato WhatsApp-first
- WhatsApp: 2 miliardi di utenti, 100 miliardi di messaggi al giorno
- 80% delle PMI in Spagna e LatAm usa WhatsApp per comunicare con i clienti — ma lo gestisce manualmente (fonte: Meta)
- In Italia, Spagna, LatAm, India, MENA: WhatsApp È il canale business. Non email, non telefonate, non form web
- I tool di booking esistenti (Calendly, SimplyBook) sono web-based e form-based. Non sono WhatsApp-native

---

## 3. Landscape Competitivo

### Mappa del mercato

```
                    SEMPLICE ←───────────────────→ COMPLESSO
                    (solo booking)                  (gestionale completo)
                         │                              │
    AI + WhatsApp:  [NOI]      CitaFlow  AgenteUno     [nessuno]
                         │         │         │           │
    AI + Voice:     Synthflow  MyAIFrontDesk Smith.ai   [nessuno]
                         │         │         │           │
    No AI:          TidyCal    Calendly    SimplyBook    Fresha/Booksy
                         │         │         │           │
                                                         │
                    Niente pagamenti ←──────────────→ Pagamenti = core
```

Noi siamo nel quadrante in alto a sinistra: AI + WhatsApp + semplice + niente pagamenti. È il quadrante meno affollato.

---

### 3.1 Gestionali completi ("tutto-in-uno")

Fanno booking + pagamenti + gestione staff + marketing + POS. Sono il "Salesforce dei barbieri":

| Tool | Prezzo | Pagamenti | WhatsApp AI | Note |
|------|--------|-----------|-------------|------|
| **Fresha** | Gratis (commissione su pagamenti) | Sì, core business | No | 120K+ saloni. Modello: booking gratuito, monetizza sui pagamenti |
| **Treatwell** | Commissione | Sì | No | Marketplace: il cliente cerca il salone su Treatwell |
| **Vagaro** | $30+/mese | Sì | No | USA-centric, gestionale pesantissimo |
| **Booksy** | $30/mese | Sì | No | Forte in barbieri. USA + Europa |
| **SimplyBook.me** | $8-50/mese | Sì (opzionale) | No | Generico, form-based, non AI |
| **Square Appointments** | $0-69/mese | Sì (Square POS) | No | Il booking è il cavallo di troia per vendere il POS |

**Differenza chiave con noi**: gestionali pesanti. Il titolare deve imparare un software complesso, gestire un backoffice, configurare decine di opzioni. I pagamenti sono il core business o l'upsell fondamentale. Per molti piccoli barbieri/estetiste sono "troppo" — vogliono solo qualcuno che risponda su WhatsApp quando sono occupati.

**Rischio**: se Fresha/Booksy aggiungono AI WhatsApp, diventano competitor diretti. Mitigazione: sono lenti a innovare, focalizzati su pagamenti, l'AI sarebbe un add-on per loro, non il core.

---

### 3.2 Scheduling puro (no AI, no WhatsApp)

Tool di prenotazione semplici, basati su link web e form:

| Tool | Prezzo | Pagamenti | WhatsApp | Successo |
|------|--------|-----------|----------|----------|
| **Calendly** | $0-16/mese | Opzionale (Stripe) | No | 80% Fortune 500, valutazione $3B+ |
| **TidyCal** | $29 lifetime | Opzionale | No | 150K+ utenti |
| **Cal.com** | $0-25/mese | Opzionale | No | Open source, crescita forte |
| **Acuity Scheduling** | $16-49/mese | Opzionale | No | Acquisito da Squarespace |

**Lezione fondamentale**: Calendly vale $3B+ e la maggior parte degli utenti NON usa i pagamenti. TidyCal ha 150K utenti con un modello lifetime $29. **Il valore è nel BOOKING, non nel payment processing.** Dimostra che un tool di solo booking, senza pagamenti, è un business enorme e validato.

**Differenza chiave con noi**: funzionano con un link web (cliente clicca → vede calendario → sceglie slot → compila form). In mercati WhatsApp-centric (Italia, Spagna, LatAm), il cliente non vuole cliccare un link — vuole scrivere su WhatsApp come fa normalmente.

---

### 3.3 AI Receptionist Voice/Phone (mercato USA)

Rispondono al TELEFONO con AI. Mercato USA dove la gente chiama ancora:

| Tool | Prezzo | Pagamenti | WhatsApp | Note |
|------|--------|-----------|----------|------|
| **My AI Front Desk** | $75-119/mese | No | No (phone + SMS) | Solo voce/telefono, budget-friendly |
| **Smith.ai** | $97+/mese | No | No | AI + umani come backup |
| **BookingBee.ai** | Non pubblico | No | No | Specifico saloni, voice AI |
| **Qlient.ai** | Non pubblico | No | No | Voice AI per beauty/spa |
| **Synthflow** | $29+/mese | No | No | Voice AI generico |

**Lezione fondamentale**: NESSUNO di questi fa pagamenti. Tutti crescono. Il valore è esclusivamente: "rispondi quando io non posso e prenota l'appuntamento". Niente POS, niente fatture, niente cassa. Valida completamente il nostro approccio senza pagamenti.

**Differenza chiave con noi**: phone-based e USA-centric. In Italia/Spagna/LatAm nessuno chiama più — scrive su WhatsApp. Competitor concettuali (stesso valore), non competitor diretti (canale e mercato diversi).

Il mercato AI receptionist voice è stimato $16B (2022) → $55B (2028). Noi facciamo la stessa cosa ma su WhatsApp invece che su telefono.

---

### 3.4 WhatsApp AI per booking — COMPETITOR DIRETTI

| Tool | Sito | Prezzo | Target | Pagamenti | Maturità |
|------|------|--------|--------|-----------|----------|
| **AgenteUno** | agenteuno.ai | €29-199/mese | Cliniche, ristoranti, estetisti (Spagna/LatAm) | No | 500+ clienti, ~€15-25K MRR |
| **CitaFlow** | citaflow.com | Non pubblico (launch) | Saloni, barbieri | No | Early, launch phase |
| **Happoin** | happoin.com | Non pubblico | Generico | No | Early |
| **Selena AI** | meetselena.ai | Free (early access) | Generico | No | Pre-revenue |
| **Beepdesk** | beepdesk.com | Non pubblico | Generico | No | Early, poca visibilità |
| **Visito AI** | visitoai.com | $49/mese (1K msg) | Hotel/travel | No | Crescita, nicchia hospitality |
| **TailorTalk** | tailortalk.ai | $29/mese | E-commerce, lead gen | No | Crescita, più sales che booking |
| **Setter AI** | trysetter.com | Non pubblico | Lead qualification | No | Crescita, focus lead, non booking |

**Nessuno di questi fa pagamenti. Tutti puntano su booking/conversazione.**

#### Dettaglio competitor più rilevanti

**AgenteUno** (il più maturo)
- Multi-canale: WhatsApp, voce, SMS, Instagram, web chat, email, Facebook Messenger
- 500+ business clienti (cliniche dentali, ristoranti, centri estetici, immobiliari)
- Setup in 5 minuti senza codice, 17 lingue
- **Debolezza**: Calendar sync NON documentato. In demo dice "not connected to a real Google Calendar". Non chiaro dove finiscono gli appuntamenti. Nessun database strutturato visibile — probabilmente solo notifica al proprietario
- **Revenue stimato**: €15-25K/mese

**CitaFlow** (il più vicino a noi)
- AI receptionist su WhatsApp + voice + web booking
- Target: saloni, barbieri
- Mercato: Spagna/LatAm
- In fase di lancio, pricing non ancora pubblico
- Ha anche voice AI (noi no)
- **Debolezza**: non ancora dominante, early stage

**Happoin**
- WhatsApp booking chatbot con Google Calendar sync
- Riduzione no-show del 30%+ con reminder
- Generico (non specializzato su un verticale)
- **Debolezza**: early stage, poco visibile

#### Confronto diretto

| Caratteristica | AgenteUno | CitaFlow | Happoin | NOI |
|---|---|---|---|---|
| WhatsApp AI conversazionale | Sì | Sì | Sì | Sì |
| Voice AI (telefono) | Sì | Sì | No | No |
| Web booking page | Sì | Sì | Sì | No (fase 2) |
| Google Calendar sync REALE | Dubbio | ? | Sì | **Sì, bidirezionale** |
| Database appuntamenti strutturato | Dubbio | ? | ? | **Sì, con stati** |
| Database clienti con storico | Dubbio | ? | ? | **Sì** |
| Dashboard admin | Sì | Sì | ? | **Sì** |
| Reminder pre-appuntamento | Sì | Sì | Sì | Sì |
| Recall / richiamo post-visita | ? | ? | ? | **Sì** |
| Multi-tenant SaaS | Sì | Sì | Sì | **Da fare** |
| Mercato primario | Spagna/LatAm | Spagna/LatAm | Globale | **Italia** |
| Risposte deterministiche da tool | ? | ? | ? | **Sì (risparmio token)** |
| Costo AI per utente | ? | ? | ? | **~€0.16/mese** |

---

## 4. Perché i Pagamenti NON Servono

### Come pagano i clienti di queste attività

| Attività | Come paga il cliente | Pagamento online serve? |
|----------|---------------------|------------------------|
| Barbiere | Contanti o POS al banco | No |
| Estetista | Contanti o POS al banco | No |
| Personal trainer | Abbonamento palestra o contanti | No |
| Dentista | Dopo la visita, in studio | No |
| Fisioterapista | Dopo la seduta | No |
| Tatuatore | Caparra Satispay/contanti, saldo alla fine | No |
| Psicologo | Bonifico o contanti dopo la seduta | No |
| Nutrizionista | Dopo il consulto | No |

Il pagamento avviene SEMPRE di persona, dopo il servizio.

### Validazione: tool di enorme successo senza pagamenti come core

| Tool | Successo | Pagamenti come core? |
|------|----------|---------------------|
| **Calendly** ($3B+ valutazione) | Enorme | No — add-on opzionale, la maggior parte non lo usa |
| **TidyCal** (150K+ utenti) | Forte | No — opzionale |
| **My AI Front Desk** ($75-119/mese) | Crescita | No — zero pagamenti |
| **Smith.ai** ($97+/mese) | Crescita | No — zero pagamenti |
| **AgenteUno** (500+ clienti) | Crescita | No — zero pagamenti |
| **Tutto il settore AI receptionist** | Crescita | Nessuno dipende dai pagamenti |

### Il valore reale del prodotto (senza pagamenti)

1. **Rispondere 24/7** — quando il titolare è impegnato, è sera, è domenica
2. **Non perdere clienti** — chi scrive e non riceve risposta va dal competitor
3. **Ridurre no-show** — reminder il giorno prima riducono le assenze del 30%+
4. **Gestire cancellazioni/spostamenti** — senza telefonate avanti e indietro
5. **Richiami** — "è passato 1 mese dall'ultimo taglio, vuoi prenotare?" genera fatturato ricorrente

Nessuna di queste richiede un sistema di pagamento.

---

## 5. Il Mercato Indirizzabile

### Italia (mercato di lancio)

| Categoria | Numero attività stimate |
|-----------|------------------------|
| Barbieri e parrucchieri | ~80.000 |
| Estetisti / centri estetici | ~50.000 |
| Fisioterapisti | ~40.000 |
| Dentisti (studi piccoli, 1-3 poltrone) | ~30.000 |
| Psicologi / terapeuti | ~130.000 (di cui ~20.000 con studio proprio) |
| Personal trainer (indipendenti) | ~20.000 |
| Tatuatori | ~10.000 |
| Nutrizionisti | ~10.000 |
| Altri (tutor, fotografi, dog groomer, meccanici) | ~50.000+ |
| **Totale Italia** | **~310.000+** |

### Target primario suggerito: Psicologi / Terapeuti (Italia)
- ~130.000 psicologi in Italia
- Non possono rispondere in seduta (50 min back-to-back)
- Zero POS necessario (pagamento a fine seduta: contanti/bonifico/Satispay)
- Usano già Google Calendar
- Nessun gestionale dominante nel settore
- Seduta media €60-100 → il bot si ripaga con 2-3 pazienti recuperati/mese
- Forte presenza Instagram, facili da targettare con ads
- Target secondari: barbieri, estetiste, personal trainer, fisioterapisti

### Espansione futura

| Mercato | Perché | Dimensione relativa |
|---------|--------|---------------------|
| Spagna | WhatsApp-dominant, cultura simile, 80% PMI usa WhatsApp | ~250K attività |
| LatAm (Brasile, Argentina, Messico, Colombia) | WhatsApp è IL canale business | Milioni |
| Portogallo | WhatsApp-dominant | ~80K |
| India | WhatsApp ubiquo, mercato enorme | Decine di milioni |
| MENA (Medio Oriente, Nord Africa) | WhatsApp molto diffuso | Milioni |

Il prodotto è intrinsecamente internazionalizzabile: il processo di booking è universale, l'AI è multi-lingua.

---

## 6. Unit Economics

### Costi AI per utente/mese (GPT-4o-mini)

| Voce | Calcolo | Costo |
|------|---------|-------|
| Input tokens | ~2.850 token/conversazione × $0.15/1M | $0.000427/conv |
| Output tokens | ~150 token/conversazione × $0.60/1M | $0.000090/conv |
| Costo per conversazione | | ~$0.0005 |
| 100 conversazioni/mese (utente medio) | | ~$0.05 |
| 300 conversazioni/mese (utente attivo) | | ~$0.16 |

### Costi WhatsApp API

| Tipo messaggio | Costo | Note |
|----------------|-------|------|
| Messaggi service (cliente scrive a noi) | GRATIS | Il cliente inizia la conversazione |
| Utility messages (reminder inviati da noi) | ~$0.05/msg (Europa) | Solo se mandiamo reminder proattivi |
| 150 reminder/mese | ~$7-10/mese | Costo significativo, va valutato |
| **Senza reminder (MVP)** | **$0** | Solo risposte a messaggi in arrivo |

### Margini per pricing tier

#### Scenario A: €29/mese (senza reminder proattivi)

| Voce | Costo/mese |
|------|-----------|
| OpenAI (GPT-4o-mini) | €0.16 |
| WhatsApp API | €0 (solo risposte) |
| Infrastruttura (server, DB, pro-rata) | €1.50 |
| Stripe fees (2.9% + €0.30) | €1.14 |
| **Totale COGS** | **€2.80** |
| **Revenue** | **€29.00** |
| **Margine lordo** | **€26.20 (90%)** |

#### Scenario B: €39/mese (con reminder)

| Voce | Costo/mese |
|------|-----------|
| OpenAI (GPT-4o-mini) | €0.16 |
| WhatsApp API (150 reminder) | €7.50 |
| Infrastruttura | €1.50 |
| Stripe fees | €1.43 |
| **Totale COGS** | **€10.59** |
| **Revenue** | **€39.00** |
| **Margine lordo** | **€28.41 (73%)** |

#### Scenario C: €29/mese (con reminder)

| Voce | Costo/mese |
|------|-----------|
| OpenAI | €0.16 |
| WhatsApp API (150 reminder) | €7.50 |
| Infrastruttura | €1.50 |
| Stripe fees | €1.14 |
| **Totale COGS** | **€10.30** |
| **Revenue** | **€29.00** |
| **Margine lordo** | **€18.70 (64%)** |

**Nota**: i reminder sono il costo più alto. Strategie per ridurli:
- Mandare reminder via email (gratis) con fallback WhatsApp
- Limitare il numero di reminder/mese inclusi nel piano
- Rendere i reminder un add-on a pagamento

### Revenue projection (Italia)

| Penetrazione | Clienti | MRR | ARR |
|-------------|---------|-----|-----|
| 0.1% (310 attività) | 310 | €9K | €108K |
| 0.5% (1.550 attività) | 1.550 | €45K | €539K |
| 1% (3.100 attività) | 3.100 | €90K | €1.08M |
| 3% (9.300 attività) | 9.300 | €270K | €3.2M |

### Break-even ads

| Metrica | Valore |
|---------|--------|
| CAC stimato (Meta ads Italia) | €50-100 |
| Payback period | 2-3 mesi |
| Budget test iniziale | €300-400 → 3-8 clienti acquisiti |
| LTV (churn 5%/mese, 20 mesi medi) | €580-780 |
| LTV/CAC ratio | 6-15x |

---

## 7. Nostri Vantaggi vs Tutti i Competitor

| Vantaggio | Dettaglio |
|-----------|----------|
| **Google Calendar sync REALE bidirezionale** | AgenteUno non ce l'ha (o non è documentato). Molti competitor notificano il proprietario senza integrare il calendario |
| **Database appuntamenti strutturato** | Con stati (prenotato/confermato/completato/cancellato/no-show). Non solo un chatbot che manda notifiche |
| **Database clienti con storico** | Sappiamo chi è il cliente, quante volte è venuto, cosa ha prenotato, quando è stato l'ultima volta |
| **Risposte deterministiche da tool results** | Nessuna "allucinazione" sugli orari disponibili. L'AI chiama tool → riceve dati reali → costruisce risposta. Risparmio token e coerenza |
| **Recall / richiamo post-visita** | "È passato 1 mese dall'ultimo taglio, vuoi prenotare?" Nessun competitor lo fa esplicitamente |
| **Dashboard admin** | Il titolare vede tutto: appuntamenti, clienti, storico, statistiche |
| **Costo AI bassissimo** | ~€0.16/cliente/mese con GPT-4o-mini. Margini >90% senza reminder, >64% con reminder |
| **Mercato Italia non presidiato** | AgenteUno e CitaFlow sono su Spagna/LatAm. Nessuno è focalizzato sull'Italia |

---

## 8. Rischi

| Rischio | Probabilità | Impatto | Mitigazione |
|---------|-------------|---------|-------------|
| Fresha/Booksy aggiungono AI WhatsApp | Media | Alto | Essere più veloci, più semplici, più economici. Loro sono elefanti lenti |
| Calendly aggiunge WhatsApp | Bassa | Alto | Calendly è USA/email-centric. WhatsApp non è nel loro DNA |
| CitaFlow/AgenteUno entrano in Italia | Media | Medio | First-mover advantage, localizzazione, relazioni dirette |
| WhatsApp cambia API / aumenta costi | Media | Alto | Rischio uguale per tutti i competitor. Diversificare su Telegram come fallback |
| Il titolare non vuole pagare €29/mese | Media | Medio | Validare con beta test. Abbassare a €19 se necessario (margine resta alto) |
| Churn alto (il titolare prova e lascia) | Media | Alto | Onboarding eccellente, metriche visibili ("hai risposto a 47 messaggi questo mese, di cui 12 fuori orario") |

---

## 9. Go-to-Market

### Acquisizione: ADS online (no vendita diretta)

| Canale | Target | Messaggio | Costo/lead stimato |
|--------|--------|-----------|-------------------|
| **Facebook/Instagram Ads** | Barbieri, estetiste, trainer, psicologi | "Non perdere più clienti che scrivono su WhatsApp quando sei occupato" | €5-15 |
| **Google Ads** | "gestionale barbiere", "prenotazione WhatsApp" | "I tuoi clienti ti scrivono su WhatsApp. Rispondi automaticamente 24/7" | €10-25 |
| **TikTok/Reels** | Demo video: "guarda come il mio barbiere risponde da solo" | Virale, dimostrativo | €3-10 |

### Funnel

```
Ad (Facebook/Instagram/TikTok)
  → Landing page con demo video
    → Trial gratuito 14 giorni (setup self-service in 5 minuti)
      → Onboarding: configura nome, servizi, orari, indirizzo
        → WhatsApp attivo, l'AI inizia a rispondere
          → Dopo 14 giorni: €29/mese o churn
```

---

## 10. Roadmap

### Fase 1 — Multi-tenant + Self-service
Trasformare il prototipo in SaaS:
- Registrazione e login per titolari
- Configurazione self-service: nome attività, indirizzo, servizi (nome + durata + prezzo), orari, regole
- Ogni attività ha il suo routing WhatsApp
- Dashboard per ogni titolare
- Billing (Stripe)

### Fase 2 — Beta + Lancio
- Beta con 10-20 attività reali nella propria zona
- Affinamento AI su conversazioni reali
- Landing page
- Prima campagna ads

### Fase 3 — Funzionalità avanzate
- Reminder pre-appuntamento (valutare costi WhatsApp vs email)
- Recall post-visita ("è passato 1 mese...")
- Web booking page (link condivisibile per chi preferisce il form)
- Multi-operatore (2-3 barbieri nello stesso salone)
- Lista d'attesa
- Analytics: no-show rate, orari di punta, servizi più richiesti

### Fase 4 — Espansione
- Spagna, LatAm
- Localizzazione marketing
- Nuove categorie di attività

---

## 11. Decisioni Prese

1. **Prodotto**: AI Receptionist su WhatsApp per prenotazioni (NON CRM, NON gestionale completo)
2. **Target primario**: psicologi italiani (poi barbieri, estetiste, trainer)
3. **Mercato lancio**: Italia
4. **Pricing**: €29/mese (valutare €39 se con reminder inclusi)
5. **Canale vendita**: Facebook/Instagram/Google ads (no vendita diretta)
6. **No pagamenti integrati**: il cliente paga di persona, non serve
7. **Architettura**: generico, configurabile via DB per qualsiasi tipo di attività
8. **MVP**: risposte a messaggi in arrivo + Calendar sync + dashboard. Reminder in fase successiva

---

## 12. Alternative Considerate e Scartate

### Personal CRM (Dex/Clay-like)
- Non conosciamo il mondo dei networker/relazioni professionali
- Competitor forti e ben finanziati (Dex, Clay, Cloze, Nat, Folk)
- Processo complesso, scenari infiniti
- Target difficile da raggiungere via ads
- Vedi appendice A per analisi competitor dettagliata

### Sales CRM light (Pipedrive-like)
- Non conosciamo abbastanza il mondo sales (esperienza Accenture era enterprise, pochi deal da €1M, non paragonabile)
- Rischio di errori di dominio grossolani non rilevabili in fase di test
- Competitor fortissimi (Pipedrive €207M/anno, HubSpot, Breakcold)
- Il target (sales professional enterprise) usa tool aziendali, non compra da solo
- Il target (sales independent) è frammentato e difficile da raggiungere
- Vedi SPEC_SALES_CRM.md per le specifiche complete (archiviate per riferimento)

---

## Appendice A: Competitor Personal CRM (per riferimento)

### Dex — "Il più amato"
- **Sito:** getdex.com | **Prezzo:** $12-20/mese
- **Target:** networker, founder, investitori, MBA
- **Killer feature:** import LinkedIn automatico, reminder a cadenza, triage contatti stile Tinder
- **Debolezze:** team 2-3 persone, Chrome extension ~80% funzionante, search a volte fallisce
- **Piattaforme:** Web + Desktop + Mobile + Browser extension

### Clay.earth — "Il più bello"
- **Sito:** clay.earth | **Prezzo:** Free / Pro ~$10/mese
- **Target:** professionisti attenti al design
- **Killer feature:** auto-import totale da email/calendar, reconnection prompts, Nexus AI
- **Debolezze:** SOLO iOS (no Android!), search rotto, no custom fields
- **Piattaforme:** iOS only

### Cloze — "Il più automatico"
- **Sito:** cloze.com | **Prezzo:** ~$17/mese (Pro)
- **Target:** originariamente personal, ora pivotato real estate
- **Killer feature:** zero input manuale, 50+ integrazioni, daily agenda AI
- **Debolezze:** UX datata, curva apprendimento ripida, fortemente pivotato real estate
- **Piattaforme:** Web + iOS + Android

### Nat.app — "Il più focalizzato"
- **Sito:** nat.app | **Prezzo:** $9-29/mese
- **Target:** consulenti, freelancer
- **Killer feature:** "losing touch" detection, meeting prep automatico, filosofia less-is-more
- **Debolezze:** SOLO Gmail, nicchia stretta
- **Piattaforme:** Web (Gmail-native)

### Monica HQ — "Il più etico"
- **Sito:** monicahq.com | **Prezzo:** $9/mese o gratis (self-hosted)
- **Target:** privacy-conscious, relazioni personali
- **Killer feature:** open source, privacy totale, journal, tracking regali
- **Debolezze:** zero AI, zero auto-import, tutto manuale
- **Piattaforme:** Web

### Folk — "Il più completo"
- **Sito:** folk.app | **Prezzo:** $20+/mese
- **Target:** team 20-50 persone
- **Killer feature:** WhatsApp integrato, multi-canale vero, AI enrichment
- **Debolezze:** troppo complesso per uso personale, overkill per freelancer
