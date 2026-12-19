// Localized static labels only. No user values, API calls, secrets or action execution.
import type { Page } from './pageNames'
export type SearchSection={page:Page;section:string;labels:string[];adminOnly?:boolean;personalOnly?:boolean}
export const searchSections:SearchSection[] = [
  {
    "page": "dashboard",
    "section": "Statistiche PEC",
    "labels": [
      "Andamento giornaliero PEC",
      "Distribuzione del traffico",
      "Traffico per casella"
    ]
  },
  {
    "page": "admin",
    "section": "Monitoraggio e integrità",
    "labels": []
  },
  {
    "page": "admin",
    "section": "Backup e ripristino",
    "labels": [
      "Piani backup",
      "Archivio backup e operazioni",
      "Nuovo profilo remoto",
      "Contenuto del backup"
    ]
  },
  {
    "page": "admin",
    "section": "Registro log e syslog",
    "labels": []
  },
  {
    "page": "admin",
    "section": "Configurazione LDAP",
    "labels": [
      "Mapping anagrafica LDAP",
      "Protezione sincronizzazione LDAP",
      "Cache autenticazione LDAP"
    ]
  },
  {
    "page": "admin",
    "section": "Permessi composizione",
    "labels": [
      "Destinatari in CCN",
      "Firme assegnate",
      "Firme obbligatorie",
      "Firme di casella"
    ]
  },
  {
    "page": "admin",
    "section": "SMTP e notifiche",
    "labels": []
  },
  {
    "page": "admin",
    "section": "Notifiche Web Push",
    "labels": []
  },
  {
    "page": "admin",
    "section": "Invii massivi",
    "labels": []
  },
  {
    "page": "admin",
    "section": "Indirizzo IP client",
    "labels": []
  },
  {
    "page": "admin",
    "section": "Gateway push Android",
    "labels": []
  },
  {
    "page": "admin",
    "section": "Antispam",
    "labels": []
  },
  {
    "page": "admin",
    "section": "Durata delle sessioni",
    "labels": []
  },
  {
    "page": "admin",
    "section": "Policy autenticazione forte",
    "labels": []
  },
  {
    "page": "admin",
    "section": "Quote e spazio caselle PEC",
    "labels": []
  },
  {
    "page": "settings",
    "section": "Il tuo profilo",
    "labels": []
  },
  {
    "page": "settings",
    "section": "Notifiche",
    "labels": [
      "Notifiche per casella PEC"
    ]
  },
  {
    "page": "security",
    "section": "Protezione account",
    "labels": []
  },
  {
    "page": "security",
    "section": "Autenticazione a più fattori",
    "labels": [
      "App di autenticazione (TOTP)",
      "Passkey"
    ]
  },
  {
    "page": "security",
    "section": "Sessioni attive",
    "labels": []
  },
  {
    "page": "customization",
    "section": "Tema personale",
    "labels": ["Grafica delle schede"]
  },
  {
    "page": "customization",
    "section": "Tema della piattaforma",
    "labels": [],
    "adminOnly": true
  },
  {
    "page": "customization",
    "section": "Logo della sidebar",
    "labels": [],
    "adminOnly": true
  },
  {
    "page": "customization",
    "section": "Firme personali",
    "labels": [],
    "personalOnly": true
  },
  {
    "page": "users",
    "section": "Elenco utenti",
    "labels": []
  },
  {
    "page": "users",
    "section": "Elenco gruppi",
    "labels": []
  },
  {
    "page": "users",
    "section": "Ruoli PEC",
    "labels": [
      "Ruoli predefiniti e personalizzati"
    ]
  },
  {
    "page": "mailboxes",
    "section": "Conservazione PEC sul provider",
    "adminOnly": true,
    "labels": ["Cancella PEC dal server", "Giorni di conservazione sul server", "Ripristina PEC sul server", "Registro operazioni provider"]
  },
  {
    "page": "mailboxes",
    "section": "Preferenze personali della casella",
    "adminOnly": true,
    "labels": []
  },
  {
    "page": "workflow",
    "section": "",
    "labels": [
      "Regole",
      "Etichette",
      "Nuova regola",
      "Modifica regola",
      "Calcolo anteprima",
      "Esecuzione regola",
      "Crea etichetta"
    ]
  },
  {
    "page": "integrations",
    "section": "",
    "labels": [
      "Crea token"
    ]
  },
  {
    "page": "bulk",
    "section": "",
    "labels": [
      "Campagne create",
      "Nuova campagna"
    ]
  },
  {
    "page": "contacts",
    "section": "",
    "labels": [
      "Nuovo contatto"
    ]
  },
  {
    "page": "audit",
    "section": "",
    "labels": [
      "Eventi registrati",
      "Ricerca eventi"
    ]
  },
  {
    "page": "admin",
    "section": "Policy password",
    "labels": []
  },
  {
    "page": "customization",
    "section": "Firma predefinita per casella",
    "labels": []
  },
  {
    "page": "admin",
    "section": "Tema e logo globali",
    "labels": []
  },
  {
    "page": "settings",
    "section": "Email",
    "labels": []
  }
]
