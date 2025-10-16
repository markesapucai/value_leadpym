// Em: frontend/src/HomePage.jsx (NOVO ARQUIVO)

import React, { useState } from 'react';
import { toast } from 'react-toastify';
import UploadComponent from './UploadComponent';
import DashboardComponent from './DashboardComponent';

function HomePage() {
    const [uploadComplete, setUploadComplete] = useState(false);

    const handleUploadSuccess = (uploadResponse) => {
        toast.success(uploadResponse.msg || "Upload bem-sucedido!");
        setUploadComplete(true);
    };

    const handleError = (errorMessage) => {
        toast.error(errorMessage || "Ocorreu um erro.");
    };

    const handleReset = () => {
        setUploadComplete(false);
    };

    return (
        <>
            {!uploadComplete ? (
                <UploadComponent onUploadSuccess={handleUploadSuccess} onError={handleError} />
            ) : (
                <DashboardComponent onReset={handleReset} />
            )}
        </>
    );
}

export default HomePage;