import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  Activity, ArrowUpRight, ArrowUp, Boxes, BriefcaseBusiness, LockKeyhole, LogOut,
  ChartNoAxesCombined, ChevronDown, Compass, LayoutDashboard,
  Menu, MessageCircle, Mic, Package, Search, ShoppingBag, Sparkles,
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
  const image = type === "stylist" ? "/agents/Anna.png" : "/agents/Ralph.png";
  const label = type === "stylist" ? "Anna, Stockline stylist" : "Ralph, Stockline business operator";
  return (
    <div className={`avatar avatar-${type} avatar-${size} ${active ? "avatar-active" : ""}`}>
      <div className="avatar-orbit orbit-one" />
      <div className="avatar-orbit orbit-two" />
      <img className="avatar-character" src={image} alt={label} />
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

function Header({ workspace, page, setMobileOpen, chatAvailable, onLogout }) {
  const title = page === "assistant" ? (workspace === "business" ? "Your business partner" : "Your personal stylist")
    : page === "overview" ? "Overview" : page === "products" ? (workspace === "business" ? "Product intelligence" : "The collection")
      : page === "inventory" ? "Demand planning" : "Discover";
  return (
    <header className="topbar">
      <button className="icon-button mobile-menu" onClick={() => setMobileOpen(true)} aria-label="Open navigation"><Menu /></button>
      <div className="breadcrumb"><span>STOCKLINE</span><span className="crumb-slash">/</span><strong>{title}</strong></div>
      <div className="topbar-actions">
        <div className="system-status"><span className={chatAvailable ? "live-dot" : ""} /> {chatAvailable ? "AI CHAT READY" : "ANALYTICS READY"}</div>
        <button className="logout-button" onClick={onLogout} title="Log out"><LogOut size={15} /><span>LOG OUT</span></button><div className="top-avatar">E</div>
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
          <div className="product-details"><strong>{product.product}</strong><span>{product.category} · {product.brand || product.colour || "Unknown"}</span></div>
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
      <Metric label="Products forecasted" value={formatNumber(metrics.articles_forecasted)} detail="Unified product set" icon={ShoppingBag} tone="lime" />
      <Metric label="Current-week units" value={formatNumber(metrics.observed_current_week_units)} detail="Observed synthetic sales" icon={ChartNoAxesCombined} tone="purple" />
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
    <FashionShowcase />
    <AgentFeature workspace={workspace} onChat={() => setPage("assistant")} />
    <ResourceContent resource={resource}>{(data) => isCustomer ? <section className="section-block"><div className="section-heading"><div><div className="eyebrow">CURRENT COLLECTION</div><h2>Find your next favourite.</h2></div><button className="text-button" onClick={() => setPage("products")}>Explore collection <ArrowUpRight size={15} /></button></div><ProductRows products={data.payload.products.slice(0, 3)} customer compact /><p className="data-note">{data.payload.limitations[0]}</p></section> : <BusinessOverview dashboard={data.payload} setPage={setPage} />}</ResourceContent>
  </motion.div>;
}

function CatalogueSearch() {
  const [query, setQuery] = useState("");
  const search = useCatalogueSearch(query);
  const ready = query.trim().length >= 2;
  return <section className="catalogue-search section-block"><div className="section-heading"><div><div className="eyebrow">CATALOGUE SEARCH</div><h2>Find a product naturally.</h2></div></div><label className="catalogue-search-input"><Search size={17} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Try: calvin klein, sweatr, dress…" aria-label="Search the connected catalogue" /></label>{ready && <div className="catalogue-search-results">{search.loading && <p className="data-note">Searching the connected catalogue…</p>}{search.error && <p className="data-note">Search could not run: {search.error}</p>}{search.data && (search.data.payload.result_count ? <><p className="data-note">{search.data.payload.result_count} catalogue matches for “{search.data.payload.query}”.</p><ProductRows products={search.data.payload.results} search /></> : <p className="data-note">No close catalogue match was found. Try another word or a shorter spelling.</p>)}</div>}</section>;
}

function ProductPage({ workspace, products, collection }) {
  const isCustomer = workspace === "customer";
  const resource = isCustomer ? collection : products;
  return <motion.div className="page-content" initial={{ opacity: 0, y: 15 }} animate={{ opacity: 1, y: 0 }}><div className="page-heading"><div><div className="eyebrow">THE PRODUCT UNIVERSE</div><h1>{isCustomer ? "The collection." : "Product intelligence."}</h1><p>{isCustomer ? "Unified catalogue records and model-backed research recommendations." : "Products ranked by the trained next-week demand model."}</p></div><div className="heading-decoration">✳</div></div>
    <CatalogueSearch />
    <ResourceContent resource={resource}>{(data) => { const records = isCustomer ? data.payload.products : data.payload.rankings; const topForecast = Math.max(...records.map((item) => Number(item.predicted_next_week_units || 0))); const profileRecommendations = isCustomer ? data.payload.personalised_recommendations?.recommendations || [] : []; return <><div className="metrics-grid"><Metric label="Products available" value={formatNumber(records.length)} detail="Connected catalogue records" icon={Package} tone="lime" /><Metric label="Top forecast" value={topForecast ? formatNumber(topForecast) : "—"} detail="Predicted next-week units" icon={TrendingUp} tone="purple" /><Metric label="Data source" value={isCustomer ? "Catalogue" : "Demand model"} detail="Backend intelligence" icon={ChartNoAxesCombined} tone="orange" /><Metric label="Dataset status" value={data.payload.dataset.dataset_type.replaceAll("_", " ")} detail="Source metadata" icon={Activity} tone="pink" /></div><div className="product-list-large"><ProductRows products={records} customer={isCustomer} /></div>{isCustomer && <section className="section-block"><div className="section-heading"><div><div className="eyebrow">RESEARCH PROFILE RECOMMENDATIONS</div><h2>Model-ranked discoveries.</h2></div></div><ProductRows products={profileRecommendations} customer /><p className="data-note">{data.payload.personalised_recommendations?.limitations?.[0]}</p></section>}<p className="data-note">{data.payload.limitations[0]}</p></>; }}</ResourceContent>
  </motion.div>;
}

function InventoryPage({ inventory }) {
  return <motion.div className="page-content" initial={{ opacity: 0, y: 15 }} animate={{ opacity: 1, y: 0 }}><div className="page-heading"><div><div className="eyebrow">UNIFIED DEMAND & INVENTORY</div><h1>Demand planning.</h1><p>One-week product forecasts produced by the trained demand model.</p></div><div className="heading-decoration">◈</div></div><ResourceContent resource={inventory}>{(data) => { const payload = data.payload; const planning = payload.replenishment; const forecast = payload.forecast; return <><div className="metrics-grid"><Metric label="Forecast horizon" value={`${forecast.forecast_horizon_days} days`} detail="Trained model window" icon={Activity} tone="lime" /><Metric label="Products forecasted" value={formatNumber(forecast.articles_forecasted)} detail="Unified product set" icon={Boxes} tone="purple" /><Metric label="Current-week units" value={formatNumber(forecast.total_observed_current_week_units)} detail="Observed synthetic sales" icon={Package} tone="orange" /><Metric label="Next-week prediction" value={formatNumber(forecast.total_predicted_units)} detail="Model output" icon={TrendingUp} tone="pink" /></div><div className="inventory-note"><Sparkles /><div><strong>Demand and inventory use the same product IDs.</strong><p>{planning.reason}</p></div></div><section className="section-block"><div className="section-heading"><div><div className="eyebrow">TOP PREDICTED DEMAND</div><h2>Products to analyse first.</h2></div></div><ProductRows products={planning.top_demand_articles.slice(0, 8)} /></section></>; }}</ResourceContent></motion.div>;
}

function TrendPage() {
  const [horizon, setHorizon] = useState(1);
  const trends = useResource(`/api/trends?horizon_weeks=${horizon}`);
  return <motion.div className="page-content" initial={{ opacity: 0, y: 15 }} animate={{ opacity: 1, y: 0 }}><div className="page-heading"><div><div className="eyebrow">TRAINED TREND FORECAST</div><h1>Discover trends.</h1><p>Category purchase-share predictions from the same connected research dataset.</p></div><div className="heading-decoration">✳</div></div><div className="trend-controls" aria-label="Trend forecast horizon">{[1, 2, 4].map((weeks) => <button key={weeks} className={horizon === weeks ? "active" : ""} onClick={() => setHorizon(weeks)}>{weeks} week{weeks > 1 ? "s" : ""}</button>)}</div><ResourceContent resource={trends}>{(data) => { const payload = data.payload; const records = payload.trends || []; return <><div className="metrics-grid"><Metric label="Forecast horizon" value={`${payload.horizon_weeks} week${payload.horizon_weeks > 1 ? "s" : ""}`} detail={`Forecast week ${payload.forecast_week}`} icon={Activity} tone="lime" /><Metric label="Categories forecasted" value={formatNumber(payload.forecast_count)} detail="Model feature categories" icon={ChartNoAxesCombined} tone="purple" /><Metric label="Forecast target" value="Purchase share" detail="Not stock or availability" icon={TrendingUp} tone="orange" /><Metric label="Held-out MAE" value={Number(payload.evaluation.mae).toFixed(3)} detail="Temporal evaluation" icon={Activity} tone="pink" /></div>{records.length ? <div className="product-list">{records.map((trend, index) => <div className="product-row" key={`${trend.family}-${trend.trend}`}><div className={`product-rank rank-${RANK_TONES[index % RANK_TONES.length]}`}>{String(index + 1).padStart(2, "0")}</div><div className="product-details"><strong>{trend.trend}</strong><span>{trend.family.replaceAll("_", " ")}</span></div><div className="product-score"><span>CURRENT SHARE</span><strong>{trend.current_share_percent.toFixed(2)}%</strong></div><div className="product-margin"><span>PREDICTED SHARE</span><strong>{trend.predicted_share_percent.toFixed(2)}%</strong></div><div className="demand-tag">{trend.change_percentage_points >= 0 ? "+" : ""}{trend.change_percentage_points.toFixed(2)} pp</div></div>)}</div> : <p className="data-note">No rising signals were predicted for this horizon.</p>}<p className="data-note">{payload.limitations[0]} {payload.limitations[1]}</p></>; }}</ResourceContent></motion.div>;
}

function ReplenishmentPanel({ replenishment }) {
  return <section className="section-block replenishment-panel"><div className="section-heading"><div><div className="eyebrow">UNIFIED INVENTORY RESEARCH</div><h2>Model-ranked stockout risk.</h2><p>Inventory, catalogue and demand predictions use the same synthetic product IDs.</p></div></div><ResourceContent resource={replenishment}>{(data) => { const payload = data.payload; const metrics = payload.metrics; return <><div className="metrics-grid"><Metric label="Product-centre snapshots" value={formatNumber(payload.product_store_snapshots_scored)} detail={`Latest: ${payload.latest_snapshot_date}`} icon={Boxes} tone="lime" /><Metric label="Demand model MAE" value={Number(metrics.demand_7d.mae).toFixed(3)} detail="Next-7-day units" icon={TrendingUp} tone="purple" /><Metric label="Stockout AUC" value={metrics.stockout_risk_7d.roc_auc === null ? "—" : Number(metrics.stockout_risk_7d.roc_auc).toFixed(3)} detail="Temporal test holdout" icon={Activity} tone="orange" /><Metric label="Model outputs" value="2" detail="Demand + stockout risk" icon={ChartNoAxesCombined} tone="pink" /></div><div className="product-list">{payload.top_stockout_risk.map((item, index) => <div className="product-row" key={`${item.product_id}-${item.store}`}><div className={`product-rank rank-${RANK_TONES[index % RANK_TONES.length]}`}>{String(index + 1).padStart(2, "0")}</div><div className="product-details"><strong>{item.product}</strong><span>{item.store}</span></div><div className="product-score"><span>ON HAND</span><strong>{formatNumber(item.stock_on_hand)}</strong></div><div className="product-margin"><span>MODEL DEMAND</span><strong>{item.predicted_next_7d_demand_units.toFixed(2)}</strong></div><div className="demand-tag">{(item.stockout_risk_probability * 100).toFixed(1)}% risk</div></div>)}</div><p className="data-note">{payload.limitations[0]} {payload.limitations[1]}</p></>; }}</ResourceContent></section>;
}

function persistentUserId() {
  const key = "stockline-user-id";
  const existing = window.sessionStorage.getItem(key);
  if (existing) return existing;
  const identifier = window.crypto?.randomUUID?.() || `user-${Date.now()}-${Math.random().toString(16).slice(2)}`;
  window.sessionStorage.setItem(key, identifier);
  return identifier;
}

function browserPersonaVoice(experience, availableVoices) {
  const preferredNames = experience === "customer"
    ? /zira|aria|jenny|samantha|ava|hazel|susan|female/i
    : /david|mark|guy|george|ravi|stefan|ryan|male/i;
  const englishVoices = availableVoices.filter((voice) => voice.lang.toLowerCase().startsWith("en"));
  return availableVoices.find((voice) => preferredNames.test(voice.name))
    || englishVoices[experience === "customer" ? 1 : 0]
    || availableVoices[experience === "customer" ? 1 : 0]
    || null;
}

function VoiceTurnButton({ workspace, userId, sessionId, onTurnStart, onTurnText, onBusyChange, disabled }) {
  const [state, setState] = useState("idle");
  const [error, setError] = useState("");
  const [systemVoices, setSystemVoices] = useState([]);
  const recorderRef = useRef(null);
  const streamRef = useRef(null);
  const speechAbortRef = useRef(null);
  const spokenTextRef = useRef("");

  useEffect(() => {
    if (!("speechSynthesis" in window)) return undefined;
    const loadVoices = () => setSystemVoices(window.speechSynthesis.getVoices());
    loadVoices();
    window.speechSynthesis.addEventListener?.("voiceschanged", loadVoices);
    return () => window.speechSynthesis.removeEventListener?.("voiceschanged", loadVoices);
  }, []);

  const label = {
    idle: "HOLD TO SPEAK",
    listening: "LISTENING · RELEASE TO SEND",
    thinking: "PROCESSING YOUR REQUEST",
    preparing: "PREPARING LOCAL VOICE",
    speaking: "STOCKLINE IS SPEAKING",
  }[state];

  function stopRecording() {
    const recorder = recorderRef.current;
    if (recorder && recorder.state === "recording") recorder.stop();
  }

  function speakWithBrowser(text, messageId) {
    if (!("speechSynthesis" in window)) {
      onTurnText(messageId, text, true);
      setState("idle");
      return;
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    const personaVoice = browserPersonaVoice(workspace, systemVoices);
    if (personaVoice) utterance.voice = personaVoice;
    utterance.rate = workspace === "customer" ? 1.08 : 0.9;
    utterance.pitch = workspace === "customer" ? 1.18 : 0.78;
    utterance.onboundary = (event) => onTurnText(messageId, text.slice(0, event.charIndex), false);
    utterance.onend = () => { onTurnText(messageId, text, true); setState("idle"); };
    utterance.onerror = () => { onTurnText(messageId, text, true); setState("idle"); };
    window.speechSynthesis.speak(utterance);
    setState("speaking");
  }

  function playSegment(segment, messageId) {
    return new Promise((resolve) => {
      const binary = window.atob(segment.audio_base64);
      const bytes = Uint8Array.from(binary, (character) => character.charCodeAt(0));
      const audioUrl = URL.createObjectURL(new Blob([bytes], { type: segment.audio_mime_type || "audio/wav" }));
      const audio = new Audio(audioUrl);
      const priorText = spokenTextRef.current;
      const separator = priorText ? " " : "";
      const fullText = `${priorText}${separator}${segment.text}`;
      const reveal = () => {
        const duration = Number.isFinite(audio.duration) && audio.duration > 0 ? audio.duration : 1;
        const letters = Math.max(1, Math.min(segment.text.length, Math.floor((audio.currentTime / duration) * segment.text.length)));
        onTurnText(messageId, `${priorText}${separator}${segment.text.slice(0, letters)}`, false);
      };
      const finish = (played) => {
        URL.revokeObjectURL(audioUrl);
        if (played) {
          spokenTextRef.current = fullText;
          onTurnText(messageId, fullText, false);
        }
        resolve(played);
      };
      audio.onplay = () => { setState("speaking"); reveal(); };
      audio.ontimeupdate = reveal;
      audio.onended = () => finish(true);
      audio.onerror = () => finish(false);
      audio.play().catch(() => finish(false));
    });
  }

  async function speakResponse(response, messageId) {
    speechAbortRef.current?.abort();
    const controller = new AbortController();
    speechAbortRef.current = controller;
    spokenTextRef.current = "";
    setState("preparing");
    try {
      const speechResponse = await fetch(`${API_BASE}/api/voice/speech/stream/${workspace}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: response }),
        signal: controller.signal,
      });
      if (!speechResponse.ok || !speechResponse.body) {
        const data = await speechResponse.json().catch(() => ({}));
        throw new Error(data.detail || "The local voice could not start.");
      }
      const reader = speechResponse.body.getReader();
      const decoder = new TextDecoder();
      let remainder = "";
      let queue = Promise.resolve(true);
      let streamFailure = "";
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        remainder += decoder.decode(value, { stream: true });
        const lines = remainder.split("\n");
        remainder = lines.pop() || "";
        for (const line of lines) {
          if (!line.trim()) continue;
          const event = JSON.parse(line);
          if (event.type === "segment") queue = queue.then((played) => played && playSegment(event, messageId));
          if (event.type === "error") streamFailure = event.detail || "The local voice could not continue.";
        }
      }
      if (remainder.trim()) {
        const event = JSON.parse(remainder);
        if (event.type === "segment") queue = queue.then((played) => played && playSegment(event, messageId));
        if (event.type === "error") streamFailure = event.detail || "The local voice could not continue.";
      }
      const played = await queue;
      if (!played || streamFailure) throw new Error(streamFailure || "Audio playback was blocked.");
      onTurnText(messageId, spokenTextRef.current || response, true);
      setState("idle");
    } catch (speechError) {
      // Keep the entire answer and a complete fallback voice if local playback fails.
      setError(speechError.message || "Local voice unavailable; using the system voice.");
      speakWithBrowser(response, messageId);
    } finally {
      if (speechAbortRef.current === controller) speechAbortRef.current = null;
    }
  }

  async function sendVoice(blob, mimeType) {
    setState("thinking");
    onBusyChange?.(true);
    try {
      const extension = mimeType.includes("mp4") ? "mp4" : mimeType.includes("ogg") ? "ogg" : "webm";
      const formData = new FormData();
      formData.append("audio", blob, `stockline-voice.${extension}`);
      formData.append("user_id", userId);
      if (sessionId) formData.append("session_id", sessionId);
      const data = await requestApi(`/api/voice/turn/${workspace}`, { method: "POST", body: formData });
      const messageId = onTurnStart(data);
      onBusyChange?.(false);
      void speakResponse(data.response, messageId);
    } catch (requestError) {
      setError(requestError.message || "Voice request failed.");
      setState("idle");
    } finally {
      onBusyChange?.(false);
    }
  }

  async function startRecording() {
    if (disabled || state !== "idle") return;
    setError("");
    try {
      if (!navigator.mediaDevices?.getUserMedia) throw new Error("Microphone access requires localhost or HTTPS and a supported browser.");
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const candidates = ["audio/webm;codecs=opus", "audio/mp4", "audio/webm", "audio/ogg;codecs=opus"];
      const selected = candidates.find((mime) => MediaRecorder.isTypeSupported(mime));
      const recorder = selected ? new MediaRecorder(stream, { mimeType: selected }) : new MediaRecorder(stream);
      recorderRef.current = recorder;
      const chunks = [];
      recorder.ondataavailable = (event) => { if (event.data.size) chunks.push(event.data); };
      recorder.onstop = () => {
        stream.getTracks().forEach((track) => track.stop());
        recorderRef.current = null;
        streamRef.current = null;
        const mimeType = recorder.mimeType || selected || "audio/webm";
        const blob = new Blob(chunks, { type: mimeType });
        if (blob.size) sendVoice(blob, mimeType);
        else { setState("idle"); setError("No audio was captured. Please try again."); }
      };
      recorder.start();
      setState("listening");
    } catch (recordingError) {
      setState("idle");
      setError(recordingError.message || "Microphone access could not start.");
    }
  }

  useEffect(() => () => {
    if (recorderRef.current?.state === "recording") recorderRef.current.stop();
    streamRef.current?.getTracks().forEach((track) => track.stop());
    speechAbortRef.current?.abort();
    window.speechSynthesis?.cancel();
  }, []);

  return <div className="voice-control"><div className={`voice-status ${state}`}><span className="voice-status-dot" />{label}</div><button type="button" className={`voice-button ${state}`} disabled={disabled || state === "thinking"} aria-label="Hold to speak" title={label} onPointerDown={startRecording} onPointerUp={stopRecording} onPointerCancel={stopRecording} onLostPointerCapture={stopRecording}><Mic size={18} /></button>{error && <div className="voice-error">{error}</div>}</div>;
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
  function startVoiceTurn(data) {
    const messageId = window.crypto?.randomUUID?.() || `voice-${Date.now()}-${Math.random().toString(16).slice(2)}`;
    setSessionId(data.session_id);
    setMessages((previous) => [
      ...previous,
      { id: `${messageId}-user`, role: "user", text: data.transcript },
      { id: messageId, role: "assistant", text: "", streaming: true },
    ]);
    return messageId;
  }
  function updateVoiceTurn(messageId, text, complete = false) {
    setMessages((previous) => previous.map((message) => (
      message.id === messageId ? { ...message, text, streaming: !complete } : message
    )));
  }
  return <motion.div className="chat-layout" key={workspace} initial={{ opacity: 0, y: 15 }} animate={{ opacity: 1, y: 0 }}><div className="chat-main"><div className="chat-welcome"><Avatar type={type} size="medium" active /><div className="eyebrow"><span className="live-dot" /> YOUR AI {isCustomer ? "STYLIST" : "OPERATIONS PARTNER"}</div><h1>{isCustomer ? <>Let&apos;s find your<br /><em>kind of style.</em></> : <>Let&apos;s make<br /><em>smarter moves.</em></>}</h1><p>{chatAvailable ? (isCustomer ? "Tell me what you are drawn to. We will find something that feels like you." : "Your business intelligence partner is ready. What should we look at first?") : "Add your Groq API key to enable live agent conversations. Connected analytics remain available now."}</p></div><div className="chat-messages">{messages.map((message, index) => <motion.div className={`chat-message ${message.role}`} key={message.id || `${message.role}-${index}`} initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>{message.role === "assistant" && <Avatar type={type} size="small" />}<div className={`message-bubble ${message.streaming && !message.text ? "typing" : ""}`}>{message.text || (message.streaming && <><i /><i /><i /></>)}</div></motion.div>)}{loading && <div className="chat-message assistant"><Avatar type={type} size="small" active /><div className="message-bubble typing"><i /><i /><i /></div></div>}</div>{messages.length === 0 && chatAvailable && <div className="suggestion-list">{suggestions.map((suggestion) => <button key={suggestion} onClick={() => send(suggestion)}>{suggestion}<ArrowUpRight size={14} /></button>)}</div>}<form className="chat-composer" onSubmit={(event) => { event.preventDefault(); send(); }}><input value={input} onChange={(event) => setInput(event.target.value)} disabled={!chatAvailable || loading} placeholder={chatAvailable ? (isCustomer ? "Tell your stylist what you are looking for…" : "Ask Stockline about your business…") : "Configure GROQ_API_KEY to enable chat"} /><div className="chat-composer-actions"><VoiceTurnButton workspace={workspace} userId={userId} sessionId={sessionId} onTurnStart={startVoiceTurn} onTurnText={updateVoiceTurn} onBusyChange={setLoading} disabled={!chatAvailable || loading} /><button type="submit" disabled={!input.trim() || loading || !chatAvailable} aria-label="Send message"><ArrowUp size={19} /></button></div></form><div className="chat-disclaimer">STOCKLINE AI · CONNECTED ANALYTICS · HUMAN REVIEW REQUIRED</div></div><aside className="chat-side"><div className="chat-side-art"><div className="art-ring" /><Avatar type={type} active /><span className="art-star">✳</span></div><div className="chat-side-copy"><div className="eyebrow">YOUR COMPANION</div><h3>{name}</h3><p>{isCustomer ? "A creative eye for your everyday. Here to make fashion feel more personal." : "A sharp mind for your business. Here to turn information into action."}</p></div><div className="chat-side-status"><span className={chatAvailable ? "live-dot" : ""} /> {chatAvailable ? "CONNECTED TO STOCKLINE" : "CHAT NEEDS API KEY"}</div></aside></motion.div>;
}


const MANNEQUIN_LOOKS = [
  { name: "THE ARCHITECT", detail: "Charcoal tailoring · Look 01", image: "/mannequins/look-01.png" },
  { name: "SOFT STRUCTURE", detail: "Ivory trench · Look 02", image: "/mannequins/look-02.png" },
  { name: "FORM / FUNCTION", detail: "Sculptural black · Look 03", image: "/mannequins/look-03.png" },
];

function FashionShowcase() {
  const [activeLook, setActiveLook] = useState(0);
  useEffect(() => {
    const timer = window.setInterval(() => {
      setActiveLook((current) => (current + 1) % MANNEQUIN_LOOKS.length);
    }, 5200);
    return () => window.clearInterval(timer);
  }, []);
  const look = MANNEQUIN_LOOKS[activeLook];

  return (
    <section className="fashion-showcase" aria-label="Stockline fashion edit">
      <div className="fashion-showcase-copy">
        <div className="eyebrow">THE STOCKLINE EDIT · 001</div>
        <h2>Fashion is<br /><em>always in motion.</em></h2>
        <p>A considered study in shape, texture and modern tailoring.</p>
        <div className="fashion-look-meta">
          <span>0{activeLook + 1} / 0{MANNEQUIN_LOOKS.length}</span>
          <strong>{look.name}</strong>
          <small>{look.detail}</small>
        </div>
        <div className="fashion-dots" role="group" aria-label="Choose a mannequin look">
          {MANNEQUIN_LOOKS.map((item, index) => (
            <button key={item.name} type="button" className={index === activeLook ? "active" : ""}
              onClick={() => setActiveLook(index)} aria-label={`Show ${item.name}`} aria-pressed={index === activeLook} />
          ))}
        </div>
      </div>
      <div className="fashion-stage">
        <div className="fashion-stage-glow" />
        <AnimatePresence mode="wait">
          <motion.img
            key={look.image}
            src={look.image}
            alt={`${look.name} mannequin outfit`}
            className="fashion-mannequin"
            initial={{ opacity: 0, rotateY: -24, scale: 0.94, x: 22 }}
            animate={{ opacity: 1, rotateY: 0, scale: 1, x: 0 }}
            exit={{ opacity: 0, rotateY: 24, scale: 0.94, x: -22 }}
            transition={{ duration: 0.85, ease: [0.22, 1, 0.36, 1] }}
          />
        </AnimatePresence>
        <span className="fashion-stage-index">STOCKLINE / ATELIER</span>
      </div>
    </section>
  );
}

function LoginScreen({ onLogin }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const configuredUser = import.meta.env.VITE_STOCKLINE_USERNAME || "stockline";
  const configuredPassword = import.meta.env.VITE_STOCKLINE_PASSWORD || "demo-access";

  function submit(event) {
    event.preventDefault();
    if (username.trim() === configuredUser && password === configuredPassword) {
      onLogin();
      return;
    }
    setError("Those credentials don't match. Please try again.");
  }

  return (
    <main className="login-screen">
      <div className="login-editorial">
        <div className="login-brand"><span className="brand-symbol">S<span>.</span></span><span>stockline<sup>®</sup></span></div>
        <div className="login-editorial-bottom">
          <span className="eyebrow">FASHION INTELLIGENCE PLATFORM</span>
          <h1>Good decisions<br />are <em>always in style.</em></h1>
          <p>One connected view of fashion, demand and opportunity.</p>
          <span className="login-edition">PRIVATE WORKSPACE · EST. 2026</span>
        </div>
      </div>
      <div className="login-panel">
        <div className="login-panel-top"><span>STOCKLINE / ACCESS</span><LockKeyhole size={17} /></div>
        <form className="login-form" onSubmit={submit}>
          <div className="eyebrow">WELCOME BACK</div>
          <h2>Enter your<br /><em>workspace.</em></h2>
          <p>Sign in to access your business intelligence and AI operator.</p>
          <label>USERNAME<input autoComplete="username" value={username} onChange={(event) => { setUsername(event.target.value); setError(""); }} placeholder="Your username" required /></label>
          <label>PASSWORD<input type="password" autoComplete="current-password" value={password} onChange={(event) => { setPassword(event.target.value); setError(""); }} placeholder="Your password" required /></label>
          {error && <div className="login-error" role="alert">{error}</div>}
          <button className="login-submit" type="submit">Enter STOCKLINE <ArrowUpRight size={17} /></button>
          <div className="login-security-note">FRONTEND ACCESS GATE · SESSION ENDS WHEN YOU CLOSE THIS TAB</div>
        </form>
        <div className="login-panel-footer">STOCKLINE® · FASHION INTELLIGENCE</div>
      </div>
    </main>
  );
}

function App() {
  const [authenticated, setAuthenticated] = useState(() => sessionStorage.getItem("stockline-access") === "granted");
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

  function logout() {
    sessionStorage.removeItem("stockline-access");
    setAuthenticated(false);
    setWorkspace("business");
    setPage("overview");
  }

  if (!authenticated) {
    return <LoginScreen onLogin={() => {
      sessionStorage.setItem("stockline-access", "granted");
      setAuthenticated(true);
    }} />;
  }

  return <div className="app-shell"><div className="ambient ambient-one" /><div className="ambient ambient-two" /><Sidebar {...{ workspace, setWorkspace, page, setPage, mobileOpen, setMobileOpen }} /><main className="main-area"><Header {...{ workspace, page, setMobileOpen, chatAvailable }} onLogout={logout} /><AnimatePresence mode="wait">{page === "assistant" ? <ChatPage key={workspace + page} workspace={workspace} chatAvailable={chatAvailable} /> : page === "products" ? <ProductPage key={workspace + page} workspace={workspace} products={products} collection={collection} /> : page === "inventory" ? <motion.div key={page}><ReplenishmentPanel replenishment={replenishment} /><InventoryPage inventory={inventory} /></motion.div> : page === "discover" ? <TrendPage key={page} /> : <Overview key={workspace + page} workspace={workspace} setPage={setPage} dashboard={dashboard} collection={collection} />}</AnimatePresence><footer className="app-footer"><span>STOCKLINE® · FASHION INTELLIGENCE</span><span>CONNECTED TO BACKEND DATA <span className="footer-star">✳</span></span></footer></main></div>;
}

export default App;
