import React from 'react'
import ReactDOM from 'react-dom/client'
import { App } from './App'
import { initializeMobileViewport } from './lib/mobileViewport'
import { initializePwa } from './lib/pwa'
import './styles.css'
import './styles/tokens.css'
import './styles/components.css'

initializeMobileViewport()
initializePwa()

ReactDOM.createRoot(document.getElementById('root')!).render(<React.StrictMode><App /></React.StrictMode>)
