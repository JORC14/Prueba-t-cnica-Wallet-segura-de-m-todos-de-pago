import { useEffect, useMemo, useState } from 'react';
import {
  BadgeCheck,
  Building2,
  CreditCard,
  Eye,
  LogOut,
  Plus,
  ShieldCheck,
  Trash2,
  UserRound,
  WalletCards,
} from 'lucide-react';
import { ApiError, api } from './api';

const methodLabels = {
  card: 'Tarjeta',
  bank_account: 'Cuenta bancaria',
  clabe: 'CLABE',
  other: 'Otro',
};

const auditLabels = {
  user_registered: 'Cuenta creada',
  login_success: 'Inicio de sesion',
  login_failed: 'Intento fallido',
  logout: 'Cierre de sesion',
  payment_methods_listed: 'Listado consultado',
  payment_method_created: 'Metodo creado',
  payment_method_viewed: 'Detalle consultado',
  payment_method_deactivated: 'Metodo desactivado',
  payment_method_duplicate_blocked: 'Duplicado bloqueado',
};

const emptyPaymentForm = {
  method_type: 'card',
  alias: '',
  institution: '',
  currency: 'MXN',
  identifier: '',
};

function AuthView({ onAuthenticated }) {
  const [mode, setMode] = useState('login');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [form, setForm] = useState({
    email: '',
    full_name: '',
    password: '',
  });

  async function handleSubmit(event) {
    event.preventDefault();
    setLoading(true);
    setError('');
    try {
      const payload =
        mode === 'register'
          ? form
          : {
              email: form.email,
              password: form.password,
            };
      const data = mode === 'register' ? await api.register(payload) : await api.login(payload);
      onAuthenticated(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="auth-shell">
      <section className="auth-panel">
        <div className="brand-row">
          <div className="brand-mark">
            <ShieldCheck size={26} />
          </div>
          <div>
            <h1>Wallet segura</h1>
            <p>Administra metodos de pago sin exponer identificadores sensibles.</p>
          </div>
        </div>

        <div className="segmented">
          <button className={mode === 'login' ? 'active' : ''} type="button" onClick={() => setMode('login')}>
            Login
          </button>
          <button className={mode === 'register' ? 'active' : ''} type="button" onClick={() => setMode('register')}>
            Registro
          </button>
        </div>

        <form className="form-grid" onSubmit={handleSubmit}>
          {mode === 'register' && (
            <label>
              Nombre completo
              <input
                value={form.full_name}
                onChange={(event) => setForm({ ...form, full_name: event.target.value })}
                minLength={2}
                maxLength={120}
                required
              />
            </label>
          )}
          <label>
            Email
            <input
              type="email"
              value={form.email}
              onChange={(event) => setForm({ ...form, email: event.target.value })}
              required
            />
          </label>
          <label>
            Password
            <input
              type="password"
              value={form.password}
              onChange={(event) => setForm({ ...form, password: event.target.value })}
              minLength={mode === 'register' ? 8 : 1}
              required
            />
          </label>
          {error && <div className="error-banner">{error}</div>}
          <button className="primary-button" disabled={loading} type="submit">
            <BadgeCheck size={18} />
            {loading ? 'Procesando...' : mode === 'register' ? 'Crear cuenta' : 'Iniciar sesion'}
          </button>
        </form>
      </section>
    </main>
  );
}

function PaymentForm({ token, onCreated }) {
  const [form, setForm] = useState(emptyPaymentForm);
  const [cardDetection, setCardDetection] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [detecting, setDetecting] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setLoading(true);
    setError('');
    try {
      await api.createPaymentMethod(token, form);
      setForm(emptyPaymentForm);
      setCardDetection(null);
      onCreated();
    } catch (err) {
      setError(err.message);
      if (err instanceof ApiError && err.status === 409) {
        await onCreated();
      }
    } finally {
      setLoading(false);
    }
  }

  async function handleDetectCard() {
    setDetecting(true);
    setError('');
    try {
      const detection = await api.detectCard(token, form.identifier);
      setCardDetection(detection);
      if (detection.detected_institution) {
        setForm((current) => ({ ...current, institution: detection.detected_institution }));
      }
    } catch (err) {
      setCardDetection(null);
      setError(err.message);
    } finally {
      setDetecting(false);
    }
  }

  return (
    <section className="form-module">
      <div className="section-title">
        <Plus size={18} />
        <h2>Alta de metodo de pago</h2>
      </div>
      <form className="payment-form" onSubmit={handleSubmit}>
        <label>
          Tipo
          <select
            value={form.method_type}
            onChange={(event) => {
              setCardDetection(null);
              setForm({ ...form, method_type: event.target.value });
            }}
          >
            {Object.entries(methodLabels).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label>
          Alias
          <input
            value={form.alias}
            onChange={(event) => setForm({ ...form, alias: event.target.value })}
            maxLength={80}
            required
          />
        </label>
        <label>
          Institucion
          <input
            value={form.institution}
            onChange={(event) => setForm({ ...form, institution: event.target.value })}
            maxLength={120}
            required
          />
        </label>
        <label>
          Moneda
          <input
            value={form.currency}
            onChange={(event) => setForm({ ...form, currency: event.target.value.toUpperCase() })}
            maxLength={3}
            required
          />
        </label>
        <label className="wide-field">
          Identificador
          <input
            value={form.identifier}
            onChange={(event) => {
              setCardDetection(null);
              setForm({ ...form, identifier: event.target.value });
            }}
            minLength={4}
            maxLength={64}
            autoComplete="off"
            required
          />
        </label>
        {form.method_type === 'card' && (
          <button
            className="secondary-button wide-field"
            disabled={detecting || form.identifier.replace(/[\s-]/g, '').length < 6}
            type="button"
            onClick={handleDetectCard}
          >
            <CreditCard size={18} />
            {detecting ? 'Detectando...' : 'Detectar banco y red'}
          </button>
        )}
        {cardDetection && (
          <div className="detection-banner wide-field">
            <strong>{cardDetection.card_brand || 'Red no identificada'}</strong>
            <span>
              {cardDetection.detected_institution || 'Banco no identificado'}
              {cardDetection.issuer_country ? ` (${cardDetection.issuer_country})` : ''}
            </span>
          </div>
        )}
        {error && <div className="error-banner wide-field">{error}</div>}
        <button className="primary-button wide-field" disabled={loading} type="submit">
          <WalletCards size={18} />
          {loading ? 'Guardando...' : 'Guardar metodo'}
        </button>
      </form>
    </section>
  );
}

function Dashboard({ session, onLogout }) {
  const [profile, setProfile] = useState(session.user);
  const [paymentMethods, setPaymentMethods] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [securitySummary, setSecuritySummary] = useState(null);
  const [summary, setSummary] = useState({ total: 0 });
  const [filters, setFilters] = useState({ status: 'active', methodType: '' });
  const [pagination, setPagination] = useState({ skip: 0, limit: 10 });
  const [selected, setSelected] = useState(null);
  const [activePanel, setActivePanel] = useState('alta');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const activeCount = useMemo(
    () => paymentMethods.filter((paymentMethod) => paymentMethod.status === 'active').length,
    [paymentMethods],
  );

  async function loadData(nextFilters = filters, nextPagination = pagination) {
    setLoading(true);
    setError('');
    try {
      const [profileData, paymentData, auditData, securityData] = await Promise.all([
        api.profile(session.access_token),
        api.listPaymentMethods(session.access_token, nextFilters, nextPagination),
        api.listAuditLogs(session.access_token),
        api.securitySummary(session.access_token),
      ]);
      setProfile(profileData);
      setPaymentMethods(paymentData.items);
      setAuditLogs(auditData.items);
      setSecuritySummary(securityData);
      setSummary({ total: paymentData.total });
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        onLogout();
        return;
      }
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  async function handleDetail(id) {
    setError('');
    try {
      const detail = await api.getPaymentMethod(session.access_token, id);
      setSelected(detail);
      setActivePanel('detalle');
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleDeactivate(id) {
    if (!window.confirm('Deseas desactivar este metodo de pago?')) {
      return;
    }
    setError('');
    try {
      await api.deactivatePaymentMethod(session.access_token, id);
      if (selected?.id === id) setSelected(null);
      setActivePanel('actividad');
      await loadData(filters, pagination);
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleLogout() {
    try {
      await api.logout(session.access_token);
    } finally {
      onLogout();
    }
  }

  function updateFilters(nextFilters) {
    const firstPage = { ...pagination, skip: 0 };
    setFilters(nextFilters);
    setPagination(firstPage);
    loadData(nextFilters, firstPage);
  }

  function updatePage(direction) {
    const nextSkip = Math.max(0, pagination.skip + direction * pagination.limit);
    const nextPagination = { ...pagination, skip: nextSkip };
    setPagination(nextPagination);
    loadData(filters, nextPagination);
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <div className="brand-row compact">
          <div className="brand-mark">
            <ShieldCheck size={24} />
          </div>
          <div>
            <h1>Wallet segura</h1>
            <p>Metodos de pago protegidos</p>
          </div>
        </div>
        <button className="icon-text-button" type="button" onClick={handleLogout} title="Cerrar sesion">
          <LogOut size={18} />
          Salir
        </button>
      </header>

      <section className="summary-grid">
        <div className="metric">
          <UserRound size={20} />
          <span>{profile.full_name}</span>
          <strong>{profile.email}</strong>
        </div>
        <div className="metric">
          <CreditCard size={20} />
          <span>Activos visibles</span>
          <strong>{activeCount}</strong>
        </div>
        <div className="metric">
          <Building2 size={20} />
          <span>Metodos encontrados</span>
          <strong>{summary.total}</strong>
        </div>
      </section>

      {error && <div className="error-banner">{error}</div>}

      <div className="workspace">
        <section className="panel list-panel">
          <div className="section-title">
            <WalletCards size={18} />
            <h2>Metodos de pago</h2>
          </div>
          <div className="filters">
            <div className="status-tabs" aria-label="Filtro de estatus">
              {[
                { label: 'Activos', value: 'active' },
                { label: 'Inactivos', value: 'inactive' },
                { label: 'Todos', value: '' },
              ].map((tab) => (
                <button
                  className={filters.status === tab.value ? 'active' : ''}
                  key={tab.label}
                  type="button"
                  onClick={() => updateFilters({ ...filters, status: tab.value })}
                >
                  {tab.label}
                </button>
              ))}
            </div>
            <select
              value={filters.methodType}
              onChange={(event) => updateFilters({ ...filters, methodType: event.target.value })}
            >
              <option value="">Todos los tipos</option>
              {Object.entries(methodLabels).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </div>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Alias</th>
                  <th>Tipo</th>
                  <th>Institucion</th>
                  <th>Identificador</th>
                  <th>Red</th>
                  <th>Estatus</th>
                  <th>Acciones</th>
                </tr>
              </thead>
              <tbody>
                {loading ? (
                  <tr>
                    <td colSpan="7">Cargando...</td>
                  </tr>
                ) : paymentMethods.length === 0 ? (
                  <tr>
                    <td colSpan="7">Sin metodos registrados.</td>
                  </tr>
                ) : (
                  paymentMethods.map((paymentMethod) => (
                    <tr key={paymentMethod.id}>
                      <td>{paymentMethod.alias}</td>
                      <td>{methodLabels[paymentMethod.method_type]}</td>
                      <td>{paymentMethod.institution}</td>
                      <td>{paymentMethod.masked_identifier}</td>
                      <td>{paymentMethod.card_brand || '-'}</td>
                      <td>
                        <span className={`status-pill ${paymentMethod.status}`}>{paymentMethod.status}</span>
                      </td>
                      <td>
                        <div className="row-actions">
                          <button type="button" onClick={() => handleDetail(paymentMethod.id)} title="Ver detalle">
                            <Eye size={16} />
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDeactivate(paymentMethod.id)}
                            disabled={paymentMethod.status === 'inactive'}
                            title="Desactivar"
                          >
                            <Trash2 size={16} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
          <div className="pagination-bar">
            <span>
              {summary.total === 0
                ? '0 resultados'
                : `${pagination.skip + 1}-${Math.min(pagination.skip + pagination.limit, summary.total)} de ${summary.total}`}
            </span>
            <div className="pagination-actions">
              <button type="button" onClick={() => updatePage(-1)} disabled={pagination.skip === 0}>
                Anterior
              </button>
              <button
                type="button"
                onClick={() => updatePage(1)}
                disabled={pagination.skip + pagination.limit >= summary.total}
              >
                Siguiente
              </button>
            </div>
          </div>
        </section>

        <aside className="wallet-module panel">
          <div className="module-tabs" aria-label="Modulo de wallet">
            {[
              { id: 'alta', label: 'Alta', icon: Plus },
              { id: 'detalle', label: 'Detalle', icon: Eye },
              { id: 'seguridad', label: 'Seguridad', icon: ShieldCheck },
              { id: 'actividad', label: 'Actividad', icon: WalletCards },
            ].map((tab) => {
              const Icon = tab.icon;
              return (
                <button
                  className={activePanel === tab.id ? 'active' : ''}
                  key={tab.id}
                  type="button"
                  onClick={() => setActivePanel(tab.id)}
                >
                  <Icon size={16} />
                  {tab.label}
                </button>
              );
            })}
          </div>

          {activePanel === 'alta' && <PaymentForm token={session.access_token} onCreated={() => loadData()} />}

          {activePanel === 'detalle' && (
            <section className="module-section detail-panel">
              <div className="section-title">
                <Eye size={18} />
                <h2>Detalle</h2>
              </div>
              {selected ? (
                <dl>
                  <dt>Alias</dt>
                  <dd>{selected.alias}</dd>
                  <dt>Tipo</dt>
                  <dd>{methodLabels[selected.method_type]}</dd>
                  <dt>Institucion</dt>
                  <dd>{selected.institution}</dd>
                  <dt>Moneda</dt>
                  <dd>{selected.currency}</dd>
                  <dt>Identificador</dt>
                  <dd>{selected.masked_identifier}</dd>
                  <dt>Red</dt>
                  <dd>{selected.card_brand || 'No identificada'}</dd>
                  <dt>Banco detectado</dt>
                  <dd>{selected.detected_institution || 'No identificado'}</dd>
                  <dt>Pais emisor</dt>
                  <dd>{selected.issuer_country || 'No identificado'}</dd>
                  <dt>Estatus</dt>
                  <dd>{selected.status}</dd>
                </dl>
              ) : (
                <p className="muted">Selecciona un metodo para ver su detalle.</p>
              )}
            </section>
          )}

          {activePanel === 'seguridad' && (
            <section className="module-section security-panel">
              <div className="section-title">
                <ShieldCheck size={18} />
                <h2>Centro de seguridad</h2>
              </div>
              <div className="security-grid">
                <div>
                  <span>Identificadores</span>
                  <strong>Cifrados</strong>
                </div>
                <div>
                  <span>Duplicados bloqueados</span>
                  <strong>{securitySummary?.duplicate_attempts_blocked ?? 0}</strong>
                </div>
                <div>
                  <span>Metodos activos</span>
                  <strong>{securitySummary?.active_methods ?? 0}</strong>
                </div>
                <div>
                  <span>Ultimo login</span>
                  <strong>
                    {securitySummary?.last_login_at
                      ? new Date(securitySummary.last_login_at).toLocaleDateString()
                      : 'Sin registro'}
                  </strong>
                </div>
              </div>
            </section>
          )}

          {activePanel === 'actividad' && (
            <section className="module-section activity-panel">
              <div className="section-title">
                <WalletCards size={18} />
                <h2>Actividad reciente</h2>
              </div>
              {auditLogs.length === 0 ? (
                <p className="muted">Aun no hay eventos registrados.</p>
              ) : (
                <ul>
                  {auditLogs.map((log) => (
                    <li key={log.id}>
                      <strong>{auditLabels[log.action] || log.action}</strong>
                      <span>{new Date(log.created_at).toLocaleString()}</span>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          )}
        </aside>
      </div>
    </main>
  );
}

export default function App() {
  const [session, setSession] = useState(() => {
    const stored = localStorage.getItem('wallet_session');
    return stored ? JSON.parse(stored) : null;
  });

  function handleAuthenticated(data) {
    localStorage.setItem('wallet_session', JSON.stringify(data));
    setSession(data);
  }

  function handleLogout() {
    localStorage.removeItem('wallet_session');
    setSession(null);
  }

  if (!session) {
    return <AuthView onAuthenticated={handleAuthenticated} />;
  }

  return <Dashboard session={session} onLogout={handleLogout} />;
}
