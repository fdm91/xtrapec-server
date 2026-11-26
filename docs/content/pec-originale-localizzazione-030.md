# PEC originali, ricevute e ricerca · MegaPEC 0.3.0-beta.1

> **Stato:** anteprima beta in collaudo. Ogni modifica deve aggiornare simultaneamente **IT, EN e documentazione**. Questo testo descrive solo funzioni presenti nel sorgente; il deploy sulla PEC del maintainer non è ancora verificato.

## Leggere una PEC certificata

Quando un messaggio contiene una busta PEC riconosciuta (`daticert.xml` con tipo `posta-certificata`) e `postacert.eml`, MegaPEC legge **in sola visualizzazione** il MIME allegato e presenta il mittente, oggetto e **corpo originale**. Il file EML della busta di trasporto rimane invariato e scaricabile: non viene sostituito dal corpo interno, né cambia alcun flag sul provider.

Il parser accetta `postacert.eml` nei formati `message/rfc822` e `application/octet-stream`. Estrae testo semplice; per messaggi HTML visualizza solo testo, senza eseguire HTML, JavaScript o risorse remote. Gli eventuali allegati del messaggio originale sono scaricabili separatamente (inclusi i file annidati nelle buste codificate come octet-stream). Se i metadati della busta non identificano una vera PEC, non promuove arbitrariamente un allegato a messaggio principale. **Non verifica la firma digitale o la conformità legale della busta.**

Per i messaggi già importati, la **visualizzazione** legge l'EML originale su richiesta ed è subito disponibile. La **ricerca nel corpo dello storico** richiede invece il comando opzionale di reindicizzazione, da eseguire solo dopo backup e a worker fermo.

## Filtrare messaggi e ricevute

- **Posta in arrivo:** le ricevute PEC tecniche riconosciute sono nascoste inizialmente; abilitare *Mostra le ricevute tecniche in Posta in arrivo* per includerle. Le ricevute restano archiviate, non vengono cancellate. La correlazione richiede `daticert.xml` riconosciuto dal worker; non è garantito che ogni formato PEC non riconosciuto venga nascosto.
- **Posta inviata:** filtro per stato di consegna (`Invio in corso`, `Inviata (SMTP)`, `Accettata`, `Consegnata`, `Errore recapito`, `Esito incerto`, ecc.). La dicitura *Consegnata* indica una ricevuta osservata, **non una firma verificata**.
- In entrambe le liste: ricerca in oggetto, mittente, destinatari e corpo indicizzato, filtro casella, data da/a inclusa (Europe/Rome) e letto/non letto. Le condizioni sono applicate sul backend **prima** della paginazione.
- **Dettaglio di un invio:** pannello ricevute inizialmente **chiuso**; pulsante *Mostra ricevute* per espanderlo e scaricare gli EML, *Nascondi ricevute* per richiuderlo.

## Reindicizzazione facoltativa dello storico

Questa procedura **non è automatica nell'upgrade** e non modifica UID, EML, assegnazioni, audit o stato dei messaggi. Richiede uno snapshot coerente del database e del volume EML, chiave Fernet custodita separatamente, worker fermo e spazio libero. Il controllo preliminare è in modalità **DRY-RUN**:

```bash
# Dalla console del container API 0.3.0-beta.1, con directory /app e DB collegato
python -m app.cli.reindex_embedded_pec
# Solo dopo conferma backup e analisi dell'output:
python -m app.cli.reindex_embedded_pec --apply
```

L'operazione può essere limitata con `--mailbox-id UUID` e controllata con `--batch-size 100`. L'anteprima non modifica dati; `--apply` aggiorna esclusivamente `body_text` e `preview` dei messaggi riconosciuti. **Non eseguire automaticamente su tutte le PEC aziendali.**

## Traduzioni obbligatorie

Ogni testo, filtro, pulsante, messaggio di stato, voce menu e documentazione nuova deve essere disponibile in italiano **e** inglese. Il guard `node scripts/check_i18n.cjs` verifica il catalogo e la presenza delle nuove pagine bilingui. In caso di mancanza la CI deve fallire. In nessun caso una modifica applicativa può essere presentata come completa senza documentazione contestuale.

## Limiti dichiarati

La verifica crittografica delle ricevute e il riconoscimento di **tutti** i formati PEC reali sono da collaudare; non sostituiamo la conservazione a norma. Non sono inclusi in questa beta LDAP/LDAPS, ruoli di gruppo, invio massivo, notifiche Web Push/Graph, un portale docs già deployato o immagini Docker Hub pubblicate.
