> **Aggiornamento beta.19:** [tema, integrazioni, campagne e limiti di collaudo](integrazioni-030b19.md). Le descrizioni di beta precedenti restano storiche se confliggenti.

> **Aggiornamento beta.11:** Invii massivi si trova nel Workspace e richiede il permesso dedicato `can_bulk_send` assegnato a utente/gruppo nella singola casella, oltre a `send`. Le impostazioni generali si trovano in Amministrazione.

# Campagne PEC personalizzate — beta.10

**Stato: funzionalità sviluppata nei sorgenti beta.10; test su PostgreSQL e provider PEC reali non eseguiti.** Non attivare su caselle di produzione prima di build frontend, migrazione verificata, backup con restore isolato e collaudo end-to-end.

## Abilitazione e autorizzazioni

Il modulo **Invii massivi** è *disabilitato di default* (`bulk_settings.enabled=false`). L'amministratore può abilitarlo dall'interfaccia e impostare l'intervallo minimo tra due PEC (10–3600 secondi, default 30). L'operatore deve possedere il permesso di **gestione** sulla casella mittente; il backend ricontrolla il permesso all'avvio e prima di ogni invio. Disabilitare l'opzione globale ferma nuovi tentativi senza cancellare i dati della campagna.

## Preparazione e personalizzazione

- Formati: CSV UTF-8 (con BOM) o Windows-1252, XLSX senza formule e testo multilinea (una PEC per riga). Il server valida gli input e rifiuta indirizzi duplicati.
- CSV/XLSX: prima riga con intestazioni univoche, inclusa `email`, `pec` o `destinatario`. Fino a 40 colonne, 2 MiB di file e **2.000 destinatari** per campagna; massimo 20 MiB di testo personalizzato complessivo.
- Esempio CSV:

```csv
email;Nome;Pratica
mario@example.com;Mario;ABC-123
anna@example.com;Anna;ABC-124
```

- Oggetto: `Comunicazione pratica {{Pratica}}`; corpo: `Gentile {{Nome}}, in allegato...`. Ogni placeholder deve avere una colonna esistente e un valore non vuoto per **ogni** destinatario.
- Prima eseguire **Verifica e anteprima**: sono mostrati numero di destinatari, colonne, placeholder e cinque messaggi campione. **Salva bozza** non invia PEC.
- Il pulsante **Avvia campagna** richiede conferma esplicita; pausa/ripresa e annullamento agiscono solo sugli invii non ancora avviati.

## Coda, stati e ricevute

Il worker unico elabora al massimo un destinatario per passaggio. Prima di aprire la connessione SMTP registra un tentativo persistente e conserva il messaggio originale in EML. Ogni riga produce una PEC distinta con `Message-ID` autonomo, senza CC/CCN collettivi. Gli stati dei destinatari includono `pending`, `sending`, `submitted`, `partial`, `unknown`, `error`, `cancelled`; i messaggi `submitted` possono successivamente ottenere ricevute di accettazione/consegna tramite la correlazione PEC preesistente. Il report CSV espone lo stato per singolo destinatario, l'ID messaggio e l'eventuale esito ricevute.

**Regola anti-duplicazione:** in caso di crash, timeout o risposta SMTP incerta, il tentativo passa a `unknown` e **non viene ritentato automaticamente**. Prima di un eventuale nuovo invio manuale verificare presso il provider se il messaggio è stato accettato. Il limite dei tentativi è deliberatamente conservativo.

## Privacy, sicurezza e vincoli

I dati delle colonne e i messaggi personalizzati sono conservati nel database, accessibili solo a operatori con permesso di gestione sulla casella; non caricare file contenenti password, chiavi o dati non necessari. I file XLSX con formule sono rifiutati. Il report CSV neutralizza celle potenzialmente interpretate come formule da Excel. Il modulo non effettua verifica crittografica delle ricevute e non sostituisce la conservazione a norma.

**Limiti attuali:** niente allegati nelle campagne, nessuna pianificazione temporale automatica e nessun ritentativo automatico di esiti `unknown`. Il rate limit è applicato dal worker singolo, non da code HA distribuite. I test provider reali rimangono necessari.

## API

`GET/PUT /api/v1/bulk-campaigns/settings` (admin), `POST /api/v1/bulk-campaigns/preview`, `POST /api/v1/bulk-campaigns` (bozza), `GET /api/v1/bulk-campaigns`, `GET /api/v1/bulk-campaigns/{id}`, `POST /api/v1/bulk-campaigns/{id}/{start|pause|cancel}`, `GET /api/v1/bulk-campaigns/{id}/export.csv`. Richieste mutative in sessione richiedono cookie + CSRF. Non usare API token esterni per aggirare i permessi.
