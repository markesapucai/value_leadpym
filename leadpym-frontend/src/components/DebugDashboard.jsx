import React, { useState, useEffect } from 'react';

const DebugDashboard = () => {
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(false);
    const [statusInfo, setStatusInfo] = useState({ code: null, url: '', error: null });

    const fetchData = async () => {
        setLoading(true);
        const token = localStorage.getItem('authToken');
        const url = `http://127.0.0.1:5000/api/dashboard-data?period=this_month`;

        setStatusInfo(prev => ({ ...prev, url }));

        try {
            const response = await fetch(url, {
                headers: { 'Authorization': `Bearer ${token}` }
            });

            const result = await response.json();
            setStatusInfo(prev => ({ ...prev, code: response.status, error: response.ok ? null : result.msg }));
            setData(result);
        } catch (err) {
            setStatusInfo(prev => ({ ...prev, code: 'FETCH_ERROR', error: err.message }));
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => { fetchData(); }, []);

    const getBorderColor = (val) => {
        if (Array.isArray(val)) return '#007bff'; // Azul
        if (typeof val === 'object' && val !== null) return '#28a745'; // Verde
        return '#6c757d'; // Cinza
    };

    return (
        <div style={{ padding: '20px', backgroundColor: '#121212', color: '#fff', minHeight: '100vh', fontFamily: 'monospace' }}>

            {/* CARD DE STATUS */}
            <div style={{ border: '2px solid #ffc107', padding: '15px', marginBottom: '20px', borderRadius: '8px' }}>
                <h2 style={{ margin: '0 0 10px 0', color: '#ffc107' }}>📡 STATUS DA REQUISIÇÃO</h2>
                <p><strong>URL:</strong> {statusInfo.url}</p>
                <p><strong>HTTP CODE:</strong> <span style={{ color: statusInfo.code === 200 ? '#28a745' : '#dc3545' }}>{statusInfo.code}</span></p>
                {statusInfo.error && <p style={{ color: '#dc3545' }}><strong>ERRO:</strong> {statusInfo.error}</p>}
                <button onClick={fetchData} disabled={loading} style={{ padding: '10px 20px', cursor: 'pointer', fontWeight: 'bold' }}>
                    {loading ? 'CARREGANDO...' : '🔄 ATUALIZAR'}
                </button>
            </div>

            {/* CARDS DINÂMICOS DO PAYLOAD */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))', gap: '20px' }}>
                {data && Object.entries(data).map(([key, value]) => (
                    <div key={key} style={{
                        border: `2px solid ${getBorderColor(value)}`,
                        padding: '15px',
                        borderRadius: '8px',
                        backgroundColor: '#1e1e1e',
                        overflow: 'hidden'
                    }}>
                        <h3 style={{ margin: '0 0 5px 0', color: getBorderColor(value) }}>Chave: "{key}"</h3>
                        <p style={{ fontSize: '0.8rem', color: '#aaa' }}>
                            TIPO: {Array.isArray(value) ? 'ARRAY' : typeof value} |
                            ITENS/CHAVES: {typeof value === 'object' && value !== null ? Object.keys(value).length : 'N/A'}
                        </p>
                        <pre style={{
                            backgroundColor: '#000',
                            padding: '10px',
                            borderRadius: '4px',
                            maxHeight: '300px',
                            overflowY: 'auto',
                            fontSize: '0.85rem'
                        }}>
                            {JSON.stringify(value, null, 2)}
                        </pre>
                    </div>
                ))}
            </div>
        </div>
    );
};

export default DebugDashboard;