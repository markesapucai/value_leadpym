import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.jsx' // O Cérebro
import './index.css'
import { BrowserRouter } from 'react-router-dom'
import { ToastContainer } from 'react-toastify'; // Se você usa react-toastify
import 'react-toastify/dist/ReactToastify.css';

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter>
      <App />
      <ToastContainer
          autoClose={3000}
          hideProgressBar={false}
          newestOnTop={false}
          closeOnClick
          rtl={false}
          pauseOnFocusLoss
          draggable
          pauseOnHover
          theme="dark" /* Combina com seu layout "Glass" */ />
    </BrowserRouter>
  </React.StrictMode>,
)