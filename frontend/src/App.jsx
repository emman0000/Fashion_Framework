import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  Activity, ArrowUpRight, ArrowUp, Boxes, BriefcaseBusiness,
  ChartNoAxesCombined, ChevronDown, Compass, LayoutDashboard,
  Menu, MessageCircle, Package, Search, ShoppingBag, Sparkles,
  TrendingUp, X,
} from "lucide-react";
import "./App.css";

const API_BASE = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");
const RANK_TONES = ["lime", "purple", "orange", "pink"];

async function requestApi(path, options) {
  const response = await fetch(`${API_BASE}${path}`, options);
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || "The Stockline service could not complete that request.");
  }
  return data;
}

function useResource(path, enabled = true) {
  const [state, setState] = useState({ loading: enabled, data: null, error: null });

  useEffect(() => {
    if (!enabled) return undefined;
    let current = true;
    requestApi(path)
      .then((data) => current && setState({ loading: false, data, error: null }))
      .catch((error) => current && setState({ loading: false, data: null, error: error.message }));
    return () => { current = false; };
  }, [path, enabled]);

  if (enabled && !state.data && !state.error) {
    return { ...state, loading: true };
  }
  return state;
}

function useCatalogueSearch(query) {
  const [state, setState] = useState({ loading: false, data: null, error: null });
  const cleaned = query.trim();
  useEffect(() => {
    const searchQuery = query.trim();
    if (searchQuery.length < 2) {
      return undefined;
    }
    let current = true;
    const timer = window.setTimeout(() => {
      setState({ loading: true, data: null, error: null });
      requestApi(`/api/catalogue/search?q=${encodeURIComponent(searchQuery)}`)
        .then((data) => current && setState({ loading: false, data, error: null }))
        .catch((error) => current && setState({ loading: false, data: null, error: error.message }));
    }, 220);
    return () => { current = false; window.clearTimeout(timer); };
  }, [query]);
  return cleaned.length < 2 ? { loading: false, data: null, error: null } : state;
}

function formatNumber(value) {
  return new Intl.NumberFormat().format(Number(value || 0));
}

function formatHistoricalPrice(value) {
  return value === null || value === undefined
    ? "—"
    : Number(value).toFixed(3);
}

function Avatar({ type = "stylist", size = "large", active = false }) {
  return (
    <div className={`avatar avatar-${type} avatar-${size} ${active ? "avatar-active" : ""}`}>
      <div className="avatar-orbit orbit-one" />
      <div className="avatar-orbit orbit-two" />
      <div className="avatar-core"><span>{type === "stylist" ? "✦" : "◈"}</span></div>
      <div className="avatar-spark spark-one">✧</div>
      <div className="avatar-spark spark-two">·</div>
    </div>
  );
}

function Sidebar({ workspace, setWorkspace, page, setPage, mobileOpen, setMobileOpen }) {
  const chooseWorkspace = (nextWorkspace, nextPage) => {
    setWorkspace(nextWorkspace);
    setPage(nextPage);
    setMobileOpen(false);
  };

  return (
    <>
      {mobileOpen && <div className="mobile-scrim" onClick={() => setMobileOpen(false)} />}
      <aside className={`sidebar ${mobileOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-symbol">S<span>.</span></div>
          <div><div className="brand-name">stockline<span>®</span></div><div className="brand-caption">FASHION INTELLIGENCE</div></div>
          <button className="mobile-close icon-button" onClick={() => setMobileOpen(false)} aria-label="Close navigation"><X /></button>
        </div>
        <div className="workspace-label">YOUR WORKSPACE</div>
        <button className={`workspace-choice ${workspace === "business" ? "selected" : ""}`} onClick={() => chooseWorkspace("business", "overview")}>
          <div className="workspace-icon business-icon"><BriefcaseBusiness size={17} /></div><span>Business studio</span><span className="nav-indicator" />
        </button>
        <button className={`workspace-choice ${workspace === "customer" ? "selected" : ""}`} onClick={() => chooseWorkspace("customer", "assistant")}>
          <div className="workspace-icon customer-icon"><ShoppingBag size={17} /></div><span>Customer studio</span><span className="nav-indicator" />
        </button>
        <div className="sidebar-divider" />
        <div className="workspace-label">WORKSPACE MENU</div>
        {workspace === "business" ? (
          <>
            <button className={`nav-link ${page === "overview" ? "active" : ""}`} onClick={() => setPage("overview")}><LayoutDashboard /> Overview</button>
            <button className={`nav-link ${page === "products" ? "active" : ""}`} onClick={() => setPage("products")}><Package /> Product intelligence</button>
            <button className={`nav-link ${page === "inventory" ? "active" : ""}`} onClick={() => setPage("inventory")}><Boxes /> Demand planning</button>
            <button className={`nav-link ${page === "assistant" ? "active" : ""}`} onClick={() => setPage("assistant")}><MessageCircle /> Business agent <span className="live-dot" /></button>
          </>
        ) : (
          <>
            <button className={`nav-link ${page === "assistant" ? "active" : ""}`} onClick={() => setPage("assistant")}><Sparkles /> Your stylist</button>
            <button className={`nav-link ${page === "discover" ? "active" : ""}`} onClick={() => setPage("discover")}><Compass /> Discover</button>
            <button className={`nav-link ${page === "products" ? "active" : ""}`} onClick={() => setPage("products")}><ShoppingBag /> Collection</button>
          </>
        )}
        <div className="sidebar-bottom">
          <div className="sidebar-agent"><div className="agent-mini"><Activity size={15} /></div><div><strong>Stockline AI</strong><span>Systems operational</span></div><span className="status-pulse" /></div>
          <div className="profile"><div className="profile-avatar">E</div><div><strong>Workspace owner</strong><span>Administrator</span></div><ChevronDown size={15} /></div>
        </div>
      </aside>
    </>
  );
}

function Header({ workspace, page, setMobileOpen, chatAvailable }) {
  const title = page === "assistant" ? (workspace === "business" ? "Your business partner" : "Your personal stylist")
    : page === "overview" ? "Overview" : page === "products" ? (workspace === "business" ? "Product intelligence" : "The collection")
      : page === "inventory" ? "Demand planning" : "Discover";
  return (
    <header className="topbar">
      <button className="icon-button mobile-menu" onClick={() => setMobileOpen(true)} aria-label="Open navigation"><Menu /></button>
      <div className="breadcrumb"><span>STOCKLINE</span><span className="crumb-slash">/</span><strong>{title}</strong></div>
      <div className="topbar-actions">
        <div className="system-status"><span className={chatAvailable ? "live-dot" : ""} /> {chatAvailable ? "AI CHAT READY" : "ANALYTICS READY"}</div>
        <div className="top-avatar">E</div>
      </div>
    </header>
  );
}

function Metric({ label, value, detail, icon: Icon, tone }) {
  return (
    <motion.div className="metric-card" whileHover={{ y: -5, scale: 1.015 }} transition={{ type: "spring", stiffness: 280 }}>
      <div className="metric-top"><span>{label}</span><div className={`metric-icon ${tone}`}><Icon size={18} /></div></div>
      <div className="metric-value">{value}</div>
      <div className="metric-foot"><span className="metric-change"><ArrowUpRight size={14} /> {detail}</span><span>LIVE ANALYSIS</span></div>
    </motion.div>
  );
}

function ResourceContent({ resource, children }) {
  if (resource.loading) return <div className="data-note">Loading connected Stockline intelligence…</div>;
  if (resource.error) return <div className="data-note">Unable to load live intelligence: {resource.error}</div>;
  return children(resource.data);
}

function ProductRows({ products, customer = false, compact = false, search = false }) {
  return (
    <div className="product-list">
      {products.map((product, index) => {
        const rank = product.rank || product.business_rank || index + 1;
        const prediction = product.predicted_next_week_units;
        const observed = product.observed_current_week_units;
        const price = product.reference_price;
        const primaryLabel = search ? "MATCH" : customer ? "HISTORICAL PRICE" : "NEXT-WEEK FORECAST";
        const primaryValue = search ? `${Math.round(Number(product.search_score || 0) * 100)}%` : customer ? formatHistoricalPrice(price) : (prediction === null || prediction === undefined ? "—" : formatNumber(prediction));
        return <motion.div className="product-row" key={product.product_id || product.product} whileHover={{ x: 5 }}>
          <div className={`product-rank rank-${RANK_TONES[(rank - 1) % RANK_TONES.length]}`}>{String(rank).padStart(2, "0")}</div>
          <div className="product-details"><strong>{product.product}</strong><span>{product.category} · {product.colour || "Unknown"}</span></div>
          <div className="product-score"><span>{primaryLabel}</span><strong>{primaryValue}</strong></div>
          {!compact && <><div className="product-margin"><span>{search ? "CATALOGUE" : customer ? "MODEL SCORE" : "CURRENT WEEK"}</span><strong>{search ? "Historical record" : customer ? (product.ranking_score === undefined ? "—" : product.ranking_score.toFixed(2)) : (observed === null || observed === undefined ? "—" : formatNumber(observed))}</strong></div><div className="demand-tag">{search ? "Fuzzy match" : customer ? "Historical profile" : "Model forecast"}</div><ArrowUpRight className="row-arrow" size={17} /></>}
        </motion.div>;
      })}
    </div>
  );
}

function AgentFeature({ workspace, onChat }) {
  const stylist = workspace === "customer";
  const type = stylist ? "stylist" : "operator";
  return <motion.section className={`agent-feature ${type}-feature`} initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
    <div className="feature-glow" /><div className="feature-copy"><div className="eyebrow"><span className="live-dot" /> MEET YOUR AI {stylist ? "STYLIST" : "OPERATIONS PARTNER"}</div><h2>{stylist ? <>Your style.<br /><em>Reimagined.</em></> : <>Think bigger.<br /><em>Move smarter.</em></>}</h2><p>{stylist ? "A little inspiration, a lot of personality. Meet your personal fashion companion." : "Your retail intelligence partner. Turning connected analysis into momentum."}</p><button className="primary-button" onClick={onChat}>{stylist ? "Meet your stylist" : "Talk to your operator"} <ArrowUpRight size={17} /></button></div>
    <div className="feature-avatar-wrap"><div className="avatar-label"><span className="live-dot" /> ONLINE NOW</div><Avatar type={type} active /><div className="floating-tag tag-top">{stylist ? "STYLE MODE ✦" : "STRATEGY MODE ◈"}</div><div className="floating-tag tag-bottom">{stylist ? "Your creative companion" : "Your retail intelligence"}</div></div><div className="feature-index">01 / 02</div>
  </motion.section>;
}

function BusinessOverview({ dashboard, setPage }) {
  const { metrics, products, dataset } = dashboard;
  return <>
    <div className="section-heading metric-heading"><div><div className="eyebrow">TRAINED DEMAND INTELLIGENCE</div><h2>Numbers with a purpose.</h2></div><span className="data-pill">{dataset.dataset_type.replaceAll("_", " ")}</span></div>
    <div className="metrics-grid">
      <Metric label="Articles forecasted" value={formatNumber(metrics.articles_forecasted)} detail="Latest active article set" icon={ShoppingBag} tone="lime" />
      <Metric label="Current-week units" value={formatNumber(metrics.observed_current_week_units)} detail="Observed historical sales" icon={ChartNoAxesCombined} tone="purple" />
      <Metric label="Next-week prediction" value={formatNumber(metrics.predicted_next_week_units)} detail="Trained model output" icon={TrendingUp} tone="orange" />
      <Metric label="Forecast horizon" value={`${metrics.forecast_horizon_days} days`} detail={`Week of ${metrics.forecast_week}`} icon={Boxes} tone="pink" />
    </div>
    <section className="section-block"><div className="section-heading"><div><div className="eyebrow">PRODUCT INTELLIGENCE</div><h2>What&apos;s moving the needle.</h2></div><button className="text-button" onClick={() => setPage("products")}>View all products <ArrowUpRight size={15} /></button></div><ProductRows products={products.slice(0, 3)} /><p className="data-note">{dashboard.summary.recommendation}</p></section>
  </>;
}

function Overview({ setPage, workspace, dashboard, collection }) {
  const isCustomer = workspace === "customer";
  const resource = isCustomer ? collection : dashboard;
  return <motion.div className="page-content" key={workspace + "-overview"} initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -12 }}>
    <div className="page-heading"><div><div className="eyebrow">CONNECTED INTELLIGENCE</div><h1>{isCustomer ? "A world of your style." : "The bigger picture."}</h1><p>{isCustomer ? "Explore the connected collection." : "Your current portfolio, connected from Stockline's intelligence services."}</p></div><div className="heading-decoration">✳</div></div>
    <AgentFeature workspace={workspace} onChat={() => setPage("assistant")} />
    <ResourceContent resource={resource}>{(data) => isCustomer ? <section className="section-block"><div className="section-heading"><div><div className="eyebrow">CURRENT COLLECTION</div><h2>Find your next favourite.</h2></div><button className="text-button" onClick={() => setPage("products")}>Explore collection <ArrowUpRight size={15} /></button></div><ProductRows products={data.payload.products.slice(0, 3)} customer compact /><p className="data-note">{data.payload.limitations[0]}</p></section> : <BusinessOverview dashboard={data.payload} setPage={setPage} />}</ResourceContent>
  </motion.div>;
}

function CatalogueSearch() {
  const [query, setQuery] = useState("");
  const search = useCatalogueSearch(query);
  const ready = query.trim().length >= 2;
  return <section className="catalogue-search section-block"><div className="section-heading"><div><div className="eyebrow">CATALOGUE SEARCH</div><h2>Find a product naturally.</h2></div></div><label className="catalogue-search-input"><Search size={17} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Try: black denim, jadd skiny, dress…" aria-label="Search the historical catalogue" /></label>{ready && <div className="catalogue-search-results">{search.loading && <p className="data-note">Searching the connected catalogue…</p>}{search.error && <p className="data-note">Search could not run: {search.error}</p>}{search.data && (search.data.payload.result_count ? <><p className="data-note">{search.data.payload.result_count} catalogue matches for “{search.data.payload.query}”.</p><ProductRows products={search.data.payload.results} search /></> : <p className="data-note">No close catalogue match was found. Try another word or a shorter spelling.</p>)}</div>}</section>;
}

function ProductPage({ workspace, products, collection }) {
  const isCustomer = workspace === "customer";
  const resource = isCustomer ? collection : products;
  return <motion.div className="page-content" initial={{ opacity: 0, y: 15 }} animate={{ opacity: 1, y: 0 }}><div className="page-heading"><div><div className="eyebrow">THE PRODUCT UNIVERSE</div><h1>{isCustomer ? "The collection." : "Product intelligence."}</h1><p>{isCustomer ? "Historical catalogue records and model-backed research recommendations." : "Articles ranked by the trained next-week demand model."}</p></div><div className="heading-decoration">✳</div></div>
    <CatalogueSearch />
    <ResourceContent resource={resource}>{(data) => { const records = isCustomer ? data.payload.products : data.payload.rankings; const topForecast = Math.max(...records.map((item) => Number(item.predicted_next_week_units || 0))); const profileRecommendations = isCustomer ? data.payload.personalised_recommendations?.recommendations || [] : []; return <><div className="metrics-grid"><Metric label="Articles available" value={formatNumber(records.length)} detail="Connected catalogue records" icon={Package} tone="lime" /><Metric label="Top forecast" value={topForecast ? formatNumber(topForecast) : "—"} detail="Predicted next-week units" icon={TrendingUp} tone="purple" /><Metric label="Data source" value={isCustomer ? "Catalogue" : "Demand model"} detail="Backend intelligence" icon={ChartNoAxesCombined} tone="orange" /><Metric label="Dataset status" value={data.payload.dataset.dataset_type.replaceAll("_", " ")} detail="Source metadata" icon={Activity} tone="pink" /></div><div className="product-list-large"><ProductRows products={records} customer={isCustomer} /></div>{isCustomer && <section className="section-block"><div className="section-heading"><div><div className="eyebrow">RESEARCH PROFILE RECOMMENDATIONS</div><h2>Model-ranked discoveries.</h2></div></div><ProductRows products={profileRecommendations} customer /><p className="data-note">{data.payload.personalised_recommendations?.limitations?.[0]}</p></section>}<p className="data-note">{data.payload.limitations[0]}</p></>; }}</ResourceContent>
  </motion.div>;
}

function InventoryPage({ inventory }) {
  return <motion.div className="page-content" initial={{ opacity: 0, y: 15 }} animate={{ opacity: 1, y: 0 }}><div className="page-heading"><div><div className="eyebrow">HISTORICAL CATALOGUE DEMAND</div><h1>Demand planning.</h1><p>One-week article forecasts produced by the trained demand model.</p></div><div className="heading-decoration">◈</div></div><ResourceContent resource={inventory}>{(data) => { const payload = data.payload; const planning = payload.replenishment; const forecast = payload.forecast; return <><div className="metrics-grid"><Metric label="Forecast horizon" value={`${forecast.forecast_horizon_days} days`} detail="Trained model window" icon={Activity} tone="lime" /><Metric label="Articles forecasted" value={formatNumber(forecast.articles_forecasted)} detail="Latest active article set" icon={Boxes} tone="purple" /><Metric label="Current-week units" value={formatNumber(forecast.total_observed_current_week_units)} detail="Observed historical sales" icon={Package} tone="orange" /><Metric label="Next-week prediction" value={formatNumber(forecast.total_predicted_units)} detail="Model output" icon={TrendingUp} tone="pink" /></div><div className="inventory-note"><Sparkles /><div><strong>Catalogue stock is unavailable for this historical demand dataset.</strong><p>{planning.reason} The trained retail inventory model is shown above.</p></div></div><section className="section-block"><div className="section-heading"><div><div className="eyebrow">TOP PREDICTED DEMAND</div><h2>Articles to analyse first.</h2></div></div><ProductRows products={planning.top_demand_articles.slice(0, 8)} /></section></>; }}</ResourceContent></motion.div>;
}

function TrendPage() {
  const [horizon, setHorizon] = useState(1);
  const trends = useResource(`/api/trends?horizon_weeks=${horizon}`);
  return <motion.div className="page-content" initial={{ opacity: 0, y: 15 }} animate={{ opacity: 1, y: 0 }}><div className="page-heading"><div><div className="eyebrow">TRAINED TREND FORECAST</div><h1>Discover trends.</h1><p>Historical purchase-share predictions from the trained trend model.</p></div><div className="heading-decoration">✳</div></div><div className="trend-controls" aria-label="Trend forecast horizon">{[1, 2, 4].map((weeks) => <button key={weeks} className={horizon === weeks ? "active" : ""} onClick={() => setHorizon(weeks)}>{weeks} week{weeks > 1 ? "s" : ""}</button>)}</div><ResourceContent resource={trends}>{(data) => { const payload = data.payload; const records = payload.trends || []; return <><div className="metrics-grid"><Metric label="Forecast horizon" value={`${payload.horizon_weeks} week${payload.horizon_weeks > 1 ? "s" : ""}`} detail={`Forecast week ${payload.forecast_week}`} icon={Activity} tone="lime" /><Metric label="Signals forecasted" value={formatNumber(payload.forecast_count)} detail="Model feature signals" icon={ChartNoAxesCombined} tone="purple" /><Metric label="Forecast target" value="Purchase share" detail="Not stock or availability" icon={TrendingUp} tone="orange" /><Metric label="Held-out WAPE" value={`${Number(payload.evaluation.wape_percent).toFixed(1)}%`} detail="Historical evaluation" icon={Activity} tone="pink" /></div>{records.length ? <div className="product-list">{records.map((trend, index) => <div className="product-row" key={`${trend.family}-${trend.trend}`}><div className={`product-rank rank-${RANK_TONES[index % RANK_TONES.length]}`}>{String(index + 1).padStart(2, "0")}</div><div className="product-details"><strong>{trend.trend}</strong><span>{trend.family.replaceAll("_", " ")}</span></div><div className="product-score"><span>CURRENT SHARE</span><strong>{trend.current_share_percent.toFixed(2)}%</strong></div><div className="product-margin"><span>PREDICTED SHARE</span><strong>{trend.predicted_share_percent.toFixed(2)}%</strong></div><div className="demand-tag">+{trend.change_percentage_points.toFixed(2)} pp</div></div>)}</div> : <p className="data-note">No rising signals were predicted for this horizon.</p>}<p className="data-note">{payload.limitations[0]} {payload.limitations[1]}</p></>; }}</ResourceContent></motion.div>;
}

function ReplenishmentPanel({ replenishment }) {
  return <section className="section-block replenishment-panel"><div className="section-heading"><div><div className="eyebrow">SEPARATE RETAIL INVENTORY RESEARCH</div><h2>Model-ranked stockout risk.</h2><p>This model uses a separate retail product catalogue; it is not joined to the historical fashion catalogue above.</p></div></div><ResourceContent resource={replenishment}>{(data) => { const payload = data.payload; const metrics = payload.metrics; return <><div className="metrics-grid"><Metric label="Product-store snapshots" value={formatNumber(payload.product_store_snapshots_scored)} detail={`Latest: ${payload.latest_snapshot_date}`} icon={Boxes} tone="lime" /><Metric label="Demand model MAE" value={Number(metrics.demand_7d.mae).toFixed(3)} detail="Next-7-day units" icon={TrendingUp} tone="purple" /><Metric label="Stockout AUC" value={Number(metrics.stockout_risk_7d.roc_auc).toFixed(3)} detail="Temporal test holdout" icon={Activity} tone="orange" /><Metric label="Model outputs" value="2" detail="Demand + stockout risk" icon={ChartNoAxesCombined} tone="pink" /></div><div className="product-list">{payload.top_stockout_risk.map((item, index) => <div className="product-row" key={`${item.product_id}-${item.store}`}><div className={`product-rank rank-${RANK_TONES[index % RANK_TONES.length]}`}>{String(index + 1).padStart(2, "0")}</div><div className="product-details"><strong>{item.product}</strong><span>{item.store} · {item.supplier}</span></div><div className="product-score"><span>ON HAND</span><strong>{formatNumber(item.stock_on_hand)}</strong></div><div className="product-margin"><span>MODEL DEMAND</span><strong>{item.predicted_next_7d_demand_units.toFixed(2)}</strong></div><div className="demand-tag">{(item.stockout_risk_probability * 100).toFixed(1)}% risk</div></div>)}</div><p className="data-note">{payload.limitations[0]} {payload.limitations[1]}</p></>; }}</ResourceContent></section>;
}

function persistentUserId() {
  const key = "stockline-user-id";
  const existing = window.sessionStorage.getItem(key);
  if (existing) return existing;
  const identifier = window.crypto?.randomUUID?.() || `user-${Date.now()}-${Math.random().toString(16).slice(2)}`;
  window.sessionStorage.setItem(key, identifier);
  return identifier;
}

function ChatPage({ workspace, chatAvailable }) {
  const isCustomer = workspace === "customer";
  const type = isCustomer ? "stylist" : "operator";
  const name = isCustomer ? "The Stylist" : "The Operator";
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const userId = useRef(persistentUserId()).current;

  async function send(text = input) {
    const value = text.trim();
    if (!value || loading || !chatAvailable) return;
    setMessages((previous) => [...previous, { role: "user", text: value }]);
    setInput("");
    setLoading(true);
    try {
      const data = await requestApi(`/api/chat/${workspace}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ user_id: userId, message: value, session_id: sessionId }) });
      setSessionId(data.session_id);
      setMessages((previous) => [...previous, { role: "assistant", text: data.response }]);
    } catch (error) {
      setMessages((previous) => [...previous, { role: "assistant", text: error.message }]);
    } finally {
      setLoading(false);
    }
  }

  const suggestions = isCustomer ? ["Help me find summer essentials", "I like relaxed, neutral styles", "What would suit everyday wear?"] : ["Give me a business overview", "Analyse my product rankings", "Prepare a purchasing recommendation"];
  return <motion.div className="chat-layout" key={workspace} initial={{ opacity: 0, y: 15 }} animate={{ opacity: 1, y: 0 }}><div className="chat-main"><div className="chat-welcome"><Avatar type={type} size="medium" active /><div className="eyebrow"><span className="live-dot" /> YOUR AI {isCustomer ? "STYLIST" : "OPERATIONS PARTNER"}</div><h1>{isCustomer ? <>Let&apos;s find your<br /><em>kind of style.</em></> : <>Let&apos;s make<br /><em>smarter moves.</em></>}</h1><p>{chatAvailable ? (isCustomer ? "Tell me what you are drawn to. We will find something that feels like you." : "Your business intelligence partner is ready. What should we look at first?") : "Add your Google API key to enable live agent conversations. Connected analytics remain available now."}</p></div><div className="chat-messages">{messages.map((message, index) => <motion.div className={`chat-message ${message.role}`} key={`${message.role}-${index}`} initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>{message.role === "assistant" && <Avatar type={type} size="small" />}<div className="message-bubble">{message.text}</div></motion.div>)}{loading && <div className="chat-message assistant"><Avatar type={type} size="small" active /><div className="message-bubble typing"><i /><i /><i /></div></div>}</div>{messages.length === 0 && chatAvailable && <div className="suggestion-list">{suggestions.map((suggestion) => <button key={suggestion} onClick={() => send(suggestion)}>{suggestion}<ArrowUpRight size={14} /></button>)}</div>}<form className="chat-composer" onSubmit={(event) => { event.preventDefault(); send(); }}><input value={input} onChange={(event) => setInput(event.target.value)} disabled={!chatAvailable} placeholder={chatAvailable ? (isCustomer ? "Tell your stylist what you are looking for…" : "Ask Stockline about your business…") : "Configure GOOGLE_API_KEY to enable chat"} /><button type="submit" disabled={!input.trim() || loading || !chatAvailable}><ArrowUp size={19} /></button></form><div className="chat-disclaimer">STOCKLINE AI · CONNECTED ANALYTICS · HUMAN REVIEW REQUIRED</div></div><aside className="chat-side"><div className="chat-side-art"><div className="art-ring" /><Avatar type={type} active /><span className="art-star">✳</span></div><div className="chat-side-copy"><div className="eyebrow">YOUR COMPANION</div><h3>{name}</h3><p>{isCustomer ? "A creative eye for your everyday. Here to make fashion feel more personal." : "A sharp mind for your business. Here to turn information into action."}</p></div><div className="chat-side-status"><span className={chatAvailable ? "live-dot" : ""} /> {chatAvailable ? "CONNECTED TO STOCKLINE" : "CHAT NEEDS API KEY"}</div></aside></motion.div>;
}

function App() {
  const [workspace, setWorkspace] = useState("business");
  const [page, setPage] = useState("overview");
  const [mobileOpen, setMobileOpen] = useState(false);
  const status = useResource("/api/status");
  const dashboard = useResource("/api/dashboard", workspace === "business" && page === "overview");
  const products = useResource("/api/products", workspace === "business" && page === "products");
  const inventory = useResource("/api/inventory", workspace === "business" && page === "inventory");
  const replenishment = useResource("/api/replenishment", workspace === "business" && page === "inventory");
  const collection = useResource("/api/collection", workspace === "customer" && (page === "overview" || page === "products"));
  const chatAvailable = Boolean(status.data?.chat_available);

  return <div className="app-shell"><div className="ambient ambient-one" /><div className="ambient ambient-two" /><Sidebar {...{ workspace, setWorkspace, page, setPage, mobileOpen, setMobileOpen }} /><main className="main-area"><Header {...{ workspace, page, setMobileOpen, chatAvailable }} /><AnimatePresence mode="wait">{page === "assistant" ? <ChatPage key={workspace + page} workspace={workspace} chatAvailable={chatAvailable} /> : page === "products" ? <ProductPage key={workspace + page} workspace={workspace} products={products} collection={collection} /> : page === "inventory" ? <motion.div key={page}><ReplenishmentPanel replenishment={replenishment} /><InventoryPage inventory={inventory} /></motion.div> : page === "discover" ? <TrendPage key={page} /> : <Overview key={workspace + page} workspace={workspace} setPage={setPage} dashboard={dashboard} collection={collection} />}</AnimatePresence><footer className="app-footer"><span>STOCKLINE® · FASHION INTELLIGENCE</span><span>CONNECTED TO BACKEND DATA <span className="footer-star">✳</span></span></footer></main></div>;
}

export default App;
