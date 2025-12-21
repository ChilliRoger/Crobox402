import { useState, useEffect } from 'react';
import { API_BASE_URL } from '../config';

export default function Dashboard({ address, authToken, onClose }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadData();
    const interval = setInterval(loadData, 30000); // Auto-refresh every 30s
    return () => clearInterval(interval);
  }, [authToken]);

  const loadData = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/dashboard/summary`, {
        headers: { 'Authorization': `Bearer ${authToken}` }
      });
      
      if (response.ok) {
        const dashboardData = await response.json();
        setData(dashboardData);
      }
    } catch (error) {
      console.error('Failed to load dashboard:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div style={styles.overlay} onClick={onClose}>
        <div style={styles.panel} onClick={(e) => e.stopPropagation()}>
          <div style={styles.header}>
            <h2>💼 Your Dashboard</h2>
            <button onClick={onClose} style={styles.closeBtn}>✕</button>
          </div>
          <div style={styles.content}>Loading...</div>
        </div>
      </div>
    );
  }

  return (
    <div style={styles.overlay} onClick={onClose}>
      <div style={styles.panel} onClick={(e) => e.stopPropagation()}>
        <div style={styles.header}>
          <h2>💼 Your Dashboard</h2>
          <button onClick={onClose} style={styles.closeBtn}>✕</button>
        </div>

        <div style={styles.content}>
          {/* Wallet Balance */}
          <section style={styles.section}>
            <h3>💰 Wallet Balance</h3>
            <div style={styles.balanceCard}>
              <div style={styles.balanceMain}>
                <span style={styles.balanceAmount}>
                  {data?.wallet?.balance_cro?.toFixed(4) || '0.00'}
                </span>
                <span style={styles.balanceCurrency}>CRO</span>
              </div>
              <div style={styles.balanceUsd}>
                ≈ ${data?.wallet?.balance_usd?.toFixed(2) || '0.00'} USD
              </div>
            </div>
          </section>

          {/* Active Services */}
          <section style={styles.section}>
            <h3>🎯 Active Services</h3>
            
            <div style={styles.serviceGroup}>
              <h4>📊 Price Monitoring ({data?.active_services?.monitoring?.count || 0})</h4>
              {data?.active_services?.monitoring?.tasks?.length > 0 ? (
                data.active_services.monitoring.tasks.map((task, i) => (
                  <div key={i} style={styles.serviceItem}>
                    <span>📊</span>
                    <div style={{ flex: 1 }}>
                      <div>{task.asset_id}</div>
                      <small>{task.condition}</small>
                    </div>
                    <span style={styles.statusBadge}>{task.status}</span>
                  </div>
                ))
              ) : (
                <p style={styles.emptyState}>No active monitoring</p>
              )}
              <div style={styles.serviceCost}>
                Monthly cost: {data?.active_services?.monitoring?.cost_cro?.toFixed(3) || '0.00'} CRO
              </div>
            </div>

            <div style={styles.serviceGroup}>
              <h4>🎯 Conditional Purchases ({data?.active_services?.conditional_purchases?.count || 0})</h4>
              {data?.active_services?.conditional_purchases?.purchases?.length > 0 ? (
                data.active_services.conditional_purchases.purchases.map((purchase, i) => (
                  <div key={i} style={styles.serviceItem}>
                    <span>🎯</span>
                    <div style={{ flex: 1 }}>
                      <div>{purchase.asset_id}</div>
                      <small>${purchase.target_price?.toLocaleString()}</small>
                    </div>
                    <span style={styles.statusBadge}>{purchase.status}</span>
                  </div>
                ))
              ) : (
                <p style={styles.emptyState}>No conditional purchases</p>
              )}
              <div style={styles.serviceCost}>
                Escrowed: {data?.active_services?.conditional_purchases?.escrowed_cro?.toFixed(2) || '0.00'} CRO
              </div>
            </div>
          </section>

          {/* Summary */}
          <section style={styles.section}>
            <h3>💳 Summary</h3>
            <div style={styles.summaryGrid}>
              <div>
                <small>Monthly Cost</small>
                <div style={styles.summaryValue}>
                  {data?.totals?.monthly_cost_cro?.toFixed(3) || '0.00'} CRO
                  <small> (${data?.totals?.monthly_cost_usd?.toFixed(2) || '0.00'})</small>
                </div>
              </div>
              <div>
                <small>Escrowed Funds</small>
                <div style={styles.summaryValue}>
                  {data?.totals?.escrowed_cro?.toFixed(2) || '0.00'} CRO
                </div>
              </div>
            </div>
          </section>
        </div>

        <div style={styles.footer}>
          <button onClick={loadData} style={styles.refreshBtn}>🔄 Refresh</button>
          <button onClick={onClose} style={styles.closeButton}>Close</button>
        </div>
      </div>
    </div>
  );
}

const styles = {
  overlay: {
    position: 'fixed',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    background: 'rgba(0, 0, 0, 0.7)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 10000,
  },
  panel: {
    background: 'linear-gradient(135deg, #1a1a2e 0%, #16213e 100%)',
    borderRadius: '16px',
    width: '90%',
    maxWidth: '900px',
    maxHeight: '85vh',
    display: 'flex',
    flexDirection: 'column',
    border: '1px solid rgba(255, 255, 255, 0.1)',
  },
  header: {
    padding: '24px',
    borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  closeBtn: {
    background: 'transparent',
    border: 'none',
    color: '#888',
    fontSize: '24px',
    cursor: 'pointer',
    padding: '8px',
  },
  content: {
    padding: '24px',
    overflowY: 'auto',
    flex: 1,
  },
  section: {
    marginBottom: '32px',
  },
  balanceCard: {
    background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
    borderRadius: '12px',
    padding: '24px',
    textAlign: 'center',
  },
  balanceMain: {
    display: 'flex',
    alignItems: 'baseline',
    justifyContent: 'center',
    gap: '8px',
    marginBottom: '8px',
  },
  balanceAmount: {
    fontSize: '48px',
    fontWeight: '700',
  },
  balanceCurrency: {
    fontSize: '24px',
    fontWeight: '600',
    opacity: 0.8,
  },
  balanceUsd: {
    fontSize: '18px',
    opacity: 0.7,
  },
  serviceGroup: {
    background: 'rgba(255, 255, 255, 0.05)',
    borderRadius: '12px',
    padding: '16px',
    marginBottom: '16px',
  },
  serviceItem: {
    display: 'flex',
    alignItems: 'center',
    gap: '12px',
    padding: '12px',
    background: 'rgba(255, 255, 255, 0.03)',
    borderRadius: '8px',
    marginBottom: '8px',
  },
  statusBadge: {
    padding: '4px 8px',
    borderRadius: '4px',
    fontSize: '11px',
    background: 'rgba(16, 185, 129, 0.2)',
    color: '#10b981',
  },
  emptyState: {
    color: '#666',
    fontSize: '14px',
    textAlign: 'center',
    padding: '24px',
    fontStyle: 'italic',
  },
  serviceCost: {
    color: '#888',
    fontSize: '13px',
    marginTop: '12px',
    paddingTop: '12px',
    borderTop: '1px solid rgba(255, 255, 255, 0.1)',
  },
  summaryGrid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(2, 1fr)',
    gap: '16px',
  },
  summaryValue: {
    fontSize: '24px',
    fontWeight: '600',
    marginTop: '8px',
  },
  footer: {
    padding: '20px 24px',
    borderTop: '1px solid rgba(255, 255, 255, 0.1)',
    display: 'flex',
    gap: '12px',
    justifyContent: 'flex-end',
  },
  refreshBtn: {
    padding: '10px 20px',
    background: 'rgba(255, 255, 255, 0.1)',
    border: 'none',
    borderRadius: '8px',
    color: '#fff',
    cursor: 'pointer',
  },
  closeButton: {
    padding: '10px 20px',
    background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
    border: 'none',
    borderRadius: '8px',
    color: '#fff',
    cursor: 'pointer',
  },
};
