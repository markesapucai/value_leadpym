import AuthWrapper from './components/AuthWrapper';
import { ToastContainer } from 'react-toastify';
import 'react-toastify/dist/ReactToastify.css';

function App() {
  return (
    <>
      {/* O sistema de alarme de incêndio do prédio inteiro */}
      <ToastContainer
        position="top-right"
        autoClose={5000}
        hideProgressBar={false}
        theme="dark"
      />
      
      {/* A única responsabilidade da portaria é chamar o síndico */}
      <AuthWrapper />
    </>
  );
}

export default App;