// Em: frontend/src/HomePage.jsx
import React from 'react';
import { useNavigate } from 'react-router-dom'; // Importe o navigate
import { toast } from 'react-toastify';
import UploadComponent from '../components/UploadComponent';

function HomePage() {
    const navigate = useNavigate(); // Hook para mudar de página

    const handleUploadSuccess = (uploadResponse) => {
        toast.success(uploadResponse.msg || "Upload bem-sucedido!");
        
        // Em vez de mudar um estado interno, navegamos para a rota 
        // que você configurou no App.jsx (que agora aponta para o Debug)
        // O resumo da importação permanece na tela para conferência. 
    };

    const handleError = (errorMessage) => {
        if (errorMessage) toast.error(errorMessage);
    };

    // O handleReset não é mais necessário aqui pois a navegação limpa o estado
    // Mas mantemos a estrutura limpa apenas com o UploadComponent
    return (
        <div className="home-page-container">
            <UploadComponent 
                onUploadSuccess={handleUploadSuccess} 
                onError={handleError} 
            />
        </div>
    );
}

export default HomePage;