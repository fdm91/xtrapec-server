# Rubrica, bozze, etichette e regole (v0.2.0)

## Rubrica personale

Da **Rubrica** è possibile creare/modificare/eliminare contatti privati, ricercarli e utilizzarli durante la composizione. Non sono sincronizzati con LDAP e non sono condivisi.

## Bozze e allegati

Da **Bozze** aprire/modificare/salvare o inviare una bozza. Le bozze appartengono al solo autore; una volta iniziato l'invio non possono essere automaticamente rispedite. Allegati fino a 5 file, 5 MiB per file e 12 MiB complessivi. Gli EML originali vengono conservati sul volume dati e gli allegati delle bozze su percorso distinto.

**Invio incerto:** un timeout SMTP potrebbe avvenire dopo l'accettazione da parte del provider. MegaPEC registra lo stato `unknown`/`uncertain`; NON ritenta autonomamente. Verificare nei sistemi del provider prima di inviare un'altra PEC.

Le risposte e gli inoltri della preview riportano il testo originale nella composizione; non riproducono un inoltro completo degli originali firmati.

## Etichette e regole

Solo amministratori e manager abilitati possono creare regole/etichette da **Regole ed etichette**. Una regola applica pattern di sottostringa (case-insensitive) su mittente/oggetto/corpo e può aggiungere etichette, smistare a un operatore con permesso di lettura o impostare lo stato. Ordinamento per priorità: la prima regola che imposta lo stato/assegnazione è prioritaria; le etichette possono accumularsi. Le regole si applicano a messaggi nuovi, non a storico importato.

## Ricevute PEC osservate

Sui messaggi in uscita compare la lista delle ricevute associate tramite metadati standard `daticert.xml` e Message-ID, scaricabili come EML. Se la PEC ha più destinatari, si passa a `delivered` soltanto dopo avere osservato ricevute valide come struttura per tutti i destinatari.

**Attenzione:** firma, certificati e autententicità del gestore NON sono verificati. Le ricevute correlate rappresentano osservazioni tecniche, non prove legali. Conservare gli EML originali e utilizzare i servizi legali del proprio provider.
