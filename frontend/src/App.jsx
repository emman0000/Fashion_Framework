
import { useState, useEffect, useRef } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  Activity, ArrowDownRight, ArrowUpRight, ArrowUp,
  Bell, Bot, Boxes, BriefcaseBusiness, ChartNoAxesCombined,
  Check, ChevronDown, CircleHelp, Command, Compass,
  LayoutDashboard, Menu, MessageCircle, Package,
  Search, Send, Settings2, ShoppingBag, Sparkles,
  TrendingUp, Users, WandSparkles, X , Mic
} from "lucide-react";
import "./App.css";

const API = "http://127.0.0.1:8000";

const products = [
  { name: "Cotton T-shirt", category: "Everyday essentials", score: 96.89, margin: "55.6%", demand: "High", color: "lime" },
  { name: "Linen shirt", category: "Summer staples", score: 84.36, margin: "53.1%", demand: "High", color: "purple" },
  { name: "Wide-leg trousers", category: "Contemporary", score: 76.59, margin: "51.4%", demand: "High", color: "orange" },
  { name: "Summer dress", category: "Seasonal edit", score: 63.02, margin: "52.4%", demand: "Medium", color: "pink" },
];

function Avatar({ type = "stylist", size = "large", active = false }) {
  const image =
    type === "stylist" ? "/agents/Anna.png" : "/agents/Ralph.png";

  const label =
    type === "stylist"
      ? "Anna, Stockline stylist"
      : "Ralph, Stockline business operator";

  return (
    <div
      className={`avatar avatar-${type} avatar-${size} ${
        active ? "avatar-active" : ""
      }`}
    >
      <div className="avatar-orbit orbit-one" />
      <div className="avatar-orbit orbit-two" />

      <img
        className="avatar-character"
        src={image}
        alt={label}
      />

      <div className="avatar-spark spark-one">✧</div>
      <div className="avatar-spark spark-two">·</div>
    </div>
  );
}

function Sidebar({ workspace, setWorkspace, page, setPage, mobileOpen, setMobileOpen }) {
  return (
    <>
      {mobileOpen && <div className="mobile-scrim" onClick={() => setMobileOpen(false)} />}
      <aside className={`sidebar ${mobileOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-symbol">S<span>.</span></div>
          <div>
            <div className="brand-name">stockline<span>®</span></div>
            <div className="brand-caption">FASHION INTELLIGENCE</div>
          </div>
          <button className="mobile-close icon-button" onClick={() => setMobileOpen(false)}><X /></button>
        </div>

        <div className="workspace-label">YOUR WORKSPACE</div>
        <button className={`workspace-choice ${workspace === "business" ? "selected" : ""}`}
          onClick={() => { setWorkspace("business"); setPage("overview"); setMobileOpen(false); }}>
          <div className="workspace-icon business-icon"><BriefcaseBusiness size={17} /></div>
          <span>Business studio</span>
          <span className="nav-indicator" />
        </button>
        <button className={`workspace-choice ${workspace === "customer" ? "selected" : ""}`}
          onClick={() => { setWorkspace("customer"); setPage("assistant"); setMobileOpen(false); }}>
          <div className="workspace-icon customer-icon"><ShoppingBag size={17} /></div>
          <span>Customer studio</span>
          <span className="nav-indicator" />
        </button>

        <div className="sidebar-divider" />
        <div className="workspace-label">WORKSPACE MENU</div>

        {workspace === "business" ? (
          <>
            <button className={`nav-link ${page === "overview" ? "active" : ""}`} onClick={() => setPage("overview")}><LayoutDashboard /> Overview</button>
            <button className={`nav-link ${page === "products" ? "active" : ""}`} onClick={() => setPage("products")}><Package /> Product intelligence</button>
            <button
  className={`nav-link ${page === "trends" ? "active" : ""}`}
  onClick={() => setPage("trends")}
>
  <Sparkles /> Trend intelligence
</button>
            <button className={`nav-link ${page === "inventory" ? "active" : ""}`} onClick={() => setPage("inventory")}><Boxes /> Inventory & demand</button>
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
          <div className="sidebar-agent">
            <div className="agent-mini"><Activity size={15} /></div>
            <div><strong>Stockline AI</strong><span>Systems operational</span></div>
            <span className="status-pulse" />
          </div>
          <button className="nav-link"><Settings2 /> Settings</button>
          <button className="nav-link"><CircleHelp /> Help centre</button>
          <div className="profile">
            <div className="profile-avatar">E</div>
            <div><strong>Workspace owner</strong><span>Administrator</span></div>
            <ChevronDown size={15} />
          </div>
        </div>
      </aside>
    </>
  );
}

function Header({ workspace, page, setMobileOpen }) {
  const title = page === "assistant"
    ? workspace === "business" ? "Your business partner" : "Your personal stylist"
    : page === "overview" ? "Overview"
    : page === "products" ? workspace === "business" ? "Product intelligence" : "The collection"
    : page === "inventory" ? "Inventory & demand" : "Discover";

  return (
    <header className="topbar">
      <button className="icon-button mobile-menu" onClick={() => setMobileOpen(true)}><Menu /></button>
      <div className="breadcrumb"><span>STOCKLINE</span><span className="crumb-slash">/</span><strong>{title}</strong></div>
      <div className="topbar-actions">
        <div className="system-status"><span className="live-dot" /> ALL SYSTEMS LIVE</div>
        <button className="icon-button"><Search /></button>
        <button className="icon-button notification"><Bell /><i /></button>
        <div className="top-avatar">E</div>
      </div>
    </header>
  );
}

function Metric({ label, value, change, icon: Icon, tone }) {
  return (
    <motion.div className="metric-card" whileHover={{ y: -5, scale: 1.015 }} transition={{ type: "spring", stiffness: 280 }}>
      <div className="metric-top"><span>{label}</span><div className={`metric-icon ${tone}`}><Icon size={18} /></div></div>
      <div className="metric-value">{value}</div>
      <div className="metric-foot"><span className="metric-change"><ArrowUpRight size={14} /> {change}</span><span>SIMULATED DATA</span></div>
    </motion.div>
  );
}

function AgentFeature({ workspace, onChat }) {
  const stylist = workspace === "customer";
  const type = stylist ? "stylist" : "operator";

  return (
    <motion.section className={`agent-feature ${type}-feature`} initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
      <div className="feature-glow" />
      <div className="feature-copy">
        <div className="eyebrow"><span className="live-dot" /> MEET YOUR AI {stylist ? "STYLIST" : "OPERATIONS PARTNER"}</div>
        <h2>{stylist ? <>Your style.<br /><em>Reimagined.</em></> : <>Think bigger.<br /><em>Move smarter.</em></>}</h2>
        <p>{stylist
          ? "A little inspiration, a lot of personality. Meet your personal fashion companion."
          : "Your intelligent retail partner. Turning data, demand and decisions into momentum."}</p>
        <button className="primary-button" onClick={onChat}>
          {stylist ? "Meet your stylist" : "Talk to your operator"} <ArrowUpRight size={17} />
        </button>
      </div>
      <div className="feature-avatar-wrap">
        <div className="avatar-label"><span className="live-dot" /> ONLINE NOW</div>
        <Avatar type={type} active />
        <div className="floating-tag tag-top">{stylist ? "STYLE MODE ✦" : "STRATEGY MODE ◈"}</div>
        <div className="floating-tag tag-bottom">{stylist ? "Your creative companion" : "Your retail intelligence"}</div>
      </div>
      <div className="feature-index">01 / 02</div>
    </motion.section>
  );
}

function Overview({ setPage, workspace }) {
  const isCustomer = workspace === "customer";
  return (
    <motion.div className="page-content" key={workspace + "-overview"} initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -12 }}>
      <div className="page-heading">
        <div><div className="eyebrow">SATURDAY, NOVEMBER 28 · SUMMER THREADS</div><h1>{isCustomer ? "A world of your style." : "The bigger picture."}</h1><p>{isCustomer ? "Explore a collection made for your everyday." : "Your business, at a glance. Let's make things happen."}</p></div>
        <div className="heading-decoration">✳</div>
      </div>

      <AgentFeature workspace={workspace} onChat={() => setPage("assistant")} />

      {isCustomer ? (
        <section className="section-block">
          <div className="section-heading"><div><div className="eyebrow">CURATED FOR THE SEASON</div><h2>Find your next favourite.</h2></div><button className="text-button" onClick={() => setPage("products")}>Explore collection <ArrowUpRight size={15}/></button></div>
          <div className="customer-collection">
            {["The everyday edit", "Summer essentials", "Easy silhouettes"].map((item, i) => <motion.div className={`collection-tile tile-${i}`} key={item} whileHover={{ y: -6 }}><span>0{i + 1} / EDIT</span><h3>{item}</h3><button onClick={() => setPage("products")}>Explore <ArrowUpRight size={15}/></button></motion.div>)}
          </div>
          <p className="data-note">Illustrative collection based on simulated project data. No live catalogue is connected yet.</p>
        </section>
      ) : (
        <>
          <div className="section-heading metric-heading"><div><div className="eyebrow">YOUR BUSINESS, DECODED</div><h2>Numbers with a purpose.</h2></div><span className="data-pill">DEMO ENVIRONMENT</span></div>
          <div className="metrics-grid">
            <Metric label="Historical units sold" value="2,610" change="Across 5 products" icon={ShoppingBag} tone="lime"/>
            <Metric label="Purchasing budget" value="$250K" change="Illustrative allocation" icon={ChartNoAxesCombined} tone="purple"/>
            <Metric label="Target gross margin" value="50%" change="Business objective" icon={TrendingUp} tone="orange"/>
            <Metric label="Product categories" value="05" change="Currently modelled" icon={Boxes} tone="pink"/>
          </div>
          <section className="section-block">
            <div className="section-heading"><div><div className="eyebrow">PRODUCT INTELLIGENCE</div><h2>What's moving the needle.</h2></div><button className="text-button" onClick={() => setPage("products")}>View all products <ArrowUpRight size={15}/></button></div>
            <div className="product-list">
              {products.slice(0, 3).map((p, i) => <motion.div className="product-row" key={p.name} whileHover={{ x: 5 }}>
                <div className={`product-rank rank-${p.color}`}>0{i + 1}</div>
                <div className="product-details"><strong>{p.name}</strong><span>{p.category}</span></div>
                <div className="product-score"><span>PRODUCT SCORE</span><strong>{p.score.toFixed(1)}</strong></div>
                <div className="product-margin"><span>GROSS MARGIN</span><strong>{p.margin}</strong></div>
                <div className="demand-tag">{p.demand} demand</div>
                <ArrowUpRight className="row-arrow" size={17}/>
              </motion.div>)}
            </div>
          </section>
        </>
      )}
    </motion.div>
  );
}


function ProductPage() {
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [targetMargin, setTargetMargin] = useState(0);

  useEffect(() => {
    async function loadProducts() {
      try {
        const response = await fetch(`${API}/api/products`);

        if (!response.ok) {
          throw new Error("Unable to load product evaluations.");
        }

        const data = await response.json();

        setProducts(data.products || []);
        setTargetMargin(data.target_gross_margin_percent || 0);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }

    loadProducts();
  }, []);

  const topProduct = products[0];

  return (
    <motion.div
      className="page-content"
      initial={{ opacity: 0, y: 15 }}
      animate={{ opacity: 1, y: 0 }}
    >
      <div className="page-heading">
        <div>
          <div className="eyebrow">THE PRODUCT UNIVERSE</div>
          <h1>Product intelligence.</h1>
          <p>Ranked using Stockline's product evaluation engine.</p>
        </div>
        <div className="heading-decoration">✳</div>
      </div>

      {loading ? (
        <p>Loading product intelligence...</p>
      ) : error ? (
        <p className="data-note">Product data unavailable: {error}</p>
      ) : (
        <>
          <div className="metrics-grid">
            <Metric
              label="Products evaluated"
              value={String(products.length).padStart(2, "0")}
              change="Evaluator results"
              icon={Package}
              tone="lime"
            />

            <Metric
              label="Top product score"
              value={topProduct?.overall_score?.toFixed(2) ?? "N/A"}
              change={topProduct?.product ?? "No products"}
              icon={TrendingUp}
              tone="purple"
            />

            <Metric
              label="Margin objective"
              value={`${targetMargin}%`}
              change="Business target"
              icon={ChartNoAxesCombined}
              tone="orange"
            />

            <Metric
              label="Dataset status"
              value="Simulated"
              change="Existing market dataset"
              icon={Activity}
              tone="pink"
            />
          </div>

          <div className="product-list product-list-large">
            {products.map((p, i) => (
              <motion.div
                className="product-row"
                key={p.product}
                whileHover={{ x: 5 }}
              >
                <div className={`product-rank rank-${["lime", "purple", "orange", "pink"][i % 4]}`}>
                  {String(p.rank).padStart(2, "0")}
                </div>

                <div className="product-details">
                  <strong>{p.product}</strong>
                  <span>{p.category}</span>
                </div>

                <div className="product-score">
                  <span>OVERALL SCORE</span>
                  <strong>{p.overall_score?.toFixed(2) ?? "N/A"}</strong>
                </div>

                <div className="product-margin">
                  <span>GROSS MARGIN</span>
                  <strong>
                    {p.projected_gross_margin_percent.toFixed(2)}%
                  </strong>
                </div>

                <div className="demand-tag">
                  {p.competitor_observed_demand ?? "Unknown"} demand
                </div>
              </motion.div>
            ))}
          </div>

          <p className="data-note">
            Rankings generated by the existing Stockline Product Evaluator.
            Underlying market data is simulated.
          </p>
        </>
      )}
    </motion.div>
  );
}


function ChatPage({ workspace }) {
  const isCustomer = workspace === "customer";
  const type = isCustomer ? "stylist" : "operator";
  const name = isCustomer ? "The Stylist" : "The Operator";

  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [sessionId, setSessionId] = useState(null);

  const [voiceState, setVoiceState] = useState("idle");
  const [voiceError, setVoiceError] = useState("");
  const [audioUrl, setAudioUrl] = useState(null);

  const recorderRef = useRef(null);
  const streamRef = useRef(null);
  const audioRef = useRef(null);
  const pressActiveRef = useRef(false);

  async function send(text = input) {
    const value = text.trim();
    if (!value || loading) return;

    setMessages(prev => [...prev, { role: "user", text: value }]);
    setInput("");
    setLoading(true);

    try {
      const response = await fetch(`${API}/api/chat/${workspace}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          user_id: "stockline_demo_user",
          message: value,
          session_id: sessionId
        })
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "The assistant could not respond.");
      }

      setSessionId(data.session_id);
      setMessages(prev => [
        ...prev,
        { role: "assistant", text: data.response }
      ]);
    } catch (error) {
      setMessages(prev => [
        ...prev,
        {
          role: "assistant",
          text: `I couldn't connect just now: ${error.message}. Please check that the Stockline backend is running.`
        }
      ]);
    } finally {
      setLoading(false);
    }
  }

  async function sendVoice(blob, mimeType) {
    setVoiceState("thinking");
    setVoiceError("");
    setLoading(true);

    try {
      const formData = new FormData();

      const extension = mimeType.includes("mp4")
        ? "mp4"
        : mimeType.includes("ogg")
          ? "ogg"
          : "webm";

      formData.append("audio", blob, `stockline-voice.${extension}`);
      formData.append("user_id", "stockline_demo_user");

      if (sessionId) {
        formData.append("session_id", sessionId);
      }

      const response = await fetch(
        `${API}/api/voice/turn/${workspace}`,
        {
          method: "POST",
          body: formData
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Voice request failed.");
      }

      setSessionId(data.session_id);

      setMessages(prev => [
        ...prev,
        { role: "user", text: data.transcript },
        { role: "assistant", text: data.response }
      ]);

      if (data.audio_base64) {
        const binary = window.atob(data.audio_base64);
        const bytes = new Uint8Array(binary.length);

        for (let i = 0; i < binary.length; i++) {
          bytes[i] = binary.charCodeAt(i);
        }

        const audioBlob = new Blob([bytes], {
          type: data.audio_mime_type || "audio/wav"
        });

        setAudioUrl(URL.createObjectURL(audioBlob));
        setVoiceState("speaking");
      } else {
        setVoiceState("idle");
      }
    } catch (error) {
      setVoiceError(error.message);
      setVoiceState("idle");
    } finally {
      setLoading(false);
    }
  }

  async function startRecording() {
    if (loading || voiceState !== "idle") return;

    setVoiceError("");

    try {
      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error(
          "Microphone access requires HTTPS or localhost and a supported browser."
        );
      }

      const stream = await navigator.mediaDevices.getUserMedia({
        audio: true
      });

      if (!pressActiveRef.current) {
        stream.getTracks().forEach(track => track.stop());
        return;
      }

      streamRef.current = stream;

      const mimeCandidates = [
        "audio/webm;codecs=opus",
        "audio/mp4",
        "audio/webm",
        "audio/ogg;codecs=opus"
      ];

      const selectedMime = mimeCandidates.find(mime =>
        MediaRecorder.isTypeSupported(mime)
      );

      const recorder = selectedMime
        ? new MediaRecorder(stream, { mimeType: selectedMime })
        : new MediaRecorder(stream);

      recorderRef.current = recorder;

      const chunks = [];

      recorder.ondataavailable = event => {
        if (event.data.size > 0) {
          chunks.push(event.data);
        }
      };

      recorder.onstop = () => {
        const actualMime = recorder.mimeType || selectedMime || "audio/webm";

        const blob = new Blob(chunks, {
          type: actualMime
        });

        stream.getTracks().forEach(track => track.stop());
        streamRef.current = null;
        recorderRef.current = null;

        if (blob.size > 0) {
          sendVoice(blob, actualMime);
        } else {
          setVoiceState("idle");
          setVoiceError("No audio was captured. Please try again.");
        }
      };

      recorder.start();
      setVoiceState("listening");

    } catch (error) {
      pressActiveRef.current = false;
      setVoiceState("idle");
      setVoiceError(error.message);
    }
  }

  function stopRecording() {
    pressActiveRef.current = false;

    const recorder = recorderRef.current;

    if (recorder && recorder.state === "recording") {
      recorder.stop();
    }
  }

  useEffect(() => {
    if (!audioUrl) return;

    const audio = audioRef.current;

    if (audio) {
      audio.play().catch(() => {
        setVoiceState("idle");
      });
    }

    return () => {
      if (audio) audio.pause();
      URL.revokeObjectURL(audioUrl);
    };
  }, [audioUrl]);

  useEffect(() => {
    return () => {
      pressActiveRef.current = false;

      if (recorderRef.current?.state === "recording") {
        recorderRef.current.stop();
      }

      streamRef.current?.getTracks().forEach(track => track.stop());

      if (audioRef.current) {
        audioRef.current.pause();
      }
    };
  }, []);

  const suggestions = isCustomer
    ? [
        "Help me find summer essentials",
        "I like relaxed, neutral styles",
        "What would suit everyday wear?"
      ]
    : [
        "Give me a business overview",
        "Analyse my product rankings",
        "Prepare a purchasing recommendation"
      ];

  const voiceLabel = {
    idle: "HOLD TO SPEAK",
    listening: "LISTENING · RELEASE TO SEND",
    thinking: "PROCESSING YOUR REQUEST",
    speaking: "STOCKLINE IS SPEAKING"
  }[voiceState];

  return (
    <motion.div
      className="chat-layout"
      key={workspace}
      initial={{ opacity: 0, y: 15 }}
      animate={{ opacity: 1, y: 0 }}
    >
      <div className="chat-main">

        <div className="chat-welcome">
          <Avatar type={type} size="hero" active />
          <div className="eyebrow">
            <span className="live-dot" />
            YOUR AI {isCustomer ? "STYLIST" : "OPERATIONS PARTNER"}
          </div>

          <h1>
            {isCustomer
              ? <>Let's find your<br /><em>kind of style.</em></>
              : <>Let's make<br /><em>smarter moves.</em></>}
          </h1>

          <p>
            {isCustomer
              ? "Tell me what you're drawn to. We'll find something that feels like you."
              : "Your business intelligence partner is ready. What should we look at first?"}
          </p>
        </div>

        <div className="chat-messages">
          {messages.map((m, i) => (
            <motion.div
              className={`chat-message ${m.role}`}
              key={i}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
            >
              {m.role === "assistant" && (
                <Avatar type={type} size="small" />
              )}
              <div className="message-bubble">{m.text}</div>
            </motion.div>
          ))}

          {loading && voiceState !== "thinking" && (
            <div className="chat-message assistant">
              <Avatar type={type} size="small" active />
              <div className="message-bubble typing">
                <i /><i /><i />
              </div>
            </div>
          )}
        </div>

        {messages.length === 0 && (
          <div className="suggestion-list">
            {suggestions.map(s => (
              <button key={s} onClick={() => send(s)}>
                {s}<ArrowUpRight size={14} />
              </button>
            ))}
          </div>
        )}

        <form
          className="chat-composer"
          onSubmit={e => {
            e.preventDefault();
            send();
          }}
        >
          <input
            value={input}
            onChange={e => setInput(e.target.value)}
            placeholder={
              isCustomer
                ? "Tell your stylist what you're looking for..."
                : "Ask Stockline about your business..."
            }
          />

          <button
            type="button"
            className={`voice-button ${voiceState}`}
            disabled={loading && voiceState !== "listening"}
            aria-label="Hold to speak"
            title={voiceLabel}
            onPointerDown={event => {
              event.preventDefault();
              event.currentTarget.setPointerCapture(event.pointerId);
              pressActiveRef.current = true;
              startRecording();
            }}
            onPointerUp={stopRecording}
            onPointerCancel={stopRecording}
            onLostPointerCapture={stopRecording}
          >
            <Mic size={18} />
          </button>

          <button
            type="submit"
            disabled={!input.trim() || loading}
          >
            <ArrowUp size={19} />
          </button>
        </form>

        <div className={`voice-status ${voiceState}`}>
          <span className="voice-status-dot" />
          {voiceLabel}
        </div>

        {voiceError && (
          <div className="voice-error">{voiceError}</div>
        )}

        {audioUrl && (
          <audio
            ref={audioRef}
            className="voice-audio-player"
            src={audioUrl}
            controls
            onEnded={() => setVoiceState("idle")}
          />
        )}

        <div className="chat-disclaimer">
          STOCKLINE AI · RESPONSES MAY NEED VERIFICATION · DEMO DATA
        </div>
      </div>

      <aside className="chat-side">
        <div className="chat-side-art">
          <div className="art-ring" />
          <Avatar type={type} active />
          <span className="art-star">✳</span>
        </div>

        <div className="chat-side-copy">
          <div className="eyebrow">YOUR COMPANION</div>
          <h3>{name}</h3>
          <p>
            {isCustomer
              ? "A creative eye for your everyday. Here to make fashion feel more personal."
              : "A sharp mind for your business. Here to turn information into action."}
          </p>
        </div>

        <div className="chat-side-status">
          <span className="live-dot" />
          CONNECTED TO STOCKLINE
        </div>
      </aside>
    </motion.div>
  );
}


function TrendPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  async function loadTrends() {
    setLoading(true);
    setError("");

    try {
      const response = await fetch(`${API}/api/trends`);
      if (!response.ok) throw new Error("Unable to load trend intelligence.");

      setData(await response.json());
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function refreshTrends() {
    setRefreshing(true);
    setError("");

    try {
      const response = await fetch(`${API}/api/trends/refresh`, {
        method: "POST",
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || "Trend refresh failed.");
      }

      await loadTrends();
    } catch (err) {
      setError(err.message);
    } finally {
      setRefreshing(false);
    }
  }

  useEffect(() => {
    loadTrends();
  }, []);

  return (
    <motion.div
      className="page-content"
      initial={{ opacity: 0, y: 15 }}
      animate={{ opacity: 1, y: 0 }}
    >
      <div className="page-heading">
        <div>
          <div className="eyebrow">FASHION MARKET INTELLIGENCE</div>
          <h1>Trend intelligence.</h1>
          <p>Discover fashion signals and emerging commercial opportunities.</p>
        </div>
        <div className="heading-decoration">✳</div>
      </div>

      <div className="section-heading">
        <div>
          <div className="eyebrow">TREND RESEARCH ENGINE</div>
          <h2>Fashion signals.</h2>
        </div>

        <button
          className="text-button"
          onClick={refreshTrends}
          disabled={refreshing}
        >
          {refreshing ? "Collecting..." : "Refresh trends"}
          <ArrowUpRight size={15} />
        </button>
      </div>

      {loading ? (
        <p>Loading fashion intelligence...</p>
      ) : error ? (
        <p className="data-note">{error}</p>
      ) : (
        <>
          <div className="metrics-grid">
            <Metric
              label="Stored signals"
              value={String(data?.total_signals ?? 0)}
              change="Collected observations"
              icon={Activity}
              tone="lime"
            />

            <Metric
              label="Classified signals"
              value={String(data?.classified_signals ?? 0)}
              change="Fashion concepts identified"
              icon={Sparkles}
              tone="purple"
            />

            <Metric
              label="Identified trends"
              value={String(data?.trends?.length ?? 0)}
              change="Existing scoring engine"
              icon={TrendingUp}
              tone="orange"
            />

            <Metric
              label="Pipeline status"
              value={data?.status === "success" ? "Ready" : "No data"}
              change="Persisted intelligence"
              icon={Activity}
              tone="pink"
            />
          </div>

          <section className="section-block">
            <div className="section-heading">
              <div>
                <div className="eyebrow">CLASSIFIED RESEARCH</div>
                <h2>Collected fashion signals.</h2>
              </div>
            </div>

            {data?.signals?.length ? (
              <div className="product-list">
                {data.signals.map((signal, index) => (
                  <div className="product-row" key={signal.signal_id || index}>
                    <div className="product-rank rank-lime">
                      {String(index + 1).padStart(2, "0")}
                    </div>

                    <div className="product-details">
                      <strong>{signal.title || "Untitled fashion article"}</strong>
                      <span>{signal.source_name || "Unknown source"}</span>
                    </div>

                    <div className="demand-tag">
                      {signal.classification_status || "Unknown"}
                    </div>

                    {signal.url && (
                      <a href={signal.url} target="_blank" rel="noreferrer">
                        <ArrowUpRight size={17} />
                      </a>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <p className="data-note">
                No fashion observations have been collected yet.
                Use Refresh trends to start the pipeline.
              </p>
            )}
          </section>


<section className="section-block">
  <div className="eyebrow">SCORING ENGINE OUTPUT</div>
  <h2>Trend scoring results.</h2>

  {data?.trends?.length ? (
    <div className="trend-results-grid">
      {data.trends.map((trend, index) => (
        <motion.div
          className="trend-result-card"
          key={trend.trend}
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: index * 0.04 }}
        >
          <div className="trend-card-top">
            <span className="trend-rank">
              {String(index + 1).padStart(2, "0")}
            </span>
            <span className="trend-score-label">
              EDITORIAL MOMENTUM
            </span>
          </div>

          <h3>{trend.trend}</h3>

          <div className="trend-momentum">
            <strong>{trend.momentum_score}</strong>
            <span>/100 momentum</span>
          </div>

          <div className="trend-score-track">
            <div
              className="trend-score-fill"
              style={{
                width: `${Math.max(0, Math.min(100, trend.momentum_score || 0))}%`
              }}
            />
          </div>

          <div className="trend-card-metrics">
            <div>
              <strong>{trend.mention_count}</strong>
              <span>Mentions</span>
            </div>
            <div>
              <strong>{trend.source_count}</strong>
              <span>Sources</span>
            </div>
            <div>
              <strong>{Math.round((trend.confidence || 0) * 100)}%</strong>
              <span>Confidence</span>
            </div>
          </div>

          <div className="trend-card-sources">
            <span>OBSERVED IN</span>
            <p>
              {trend.sources?.join(" · ") || "No sources available"}
            </p>
          </div>

          <div className="trend-card-footer">
            <span>{trend.score_type}</span>
            <span>
              {trend.growth_status?.replaceAll("_", " ")}
            </span>
          </div>
        </motion.div>
      ))}
    </div>
  ) : (
    <p className="data-note">
      No scored trends are available yet.
    </p>
  )}
</section>

          <p className="data-note">
            Editorial attention is not proof of consumer demand.
            Trend scores are heuristic rather than trained predictions.
          </p>
        </>
      )}
    </motion.div>
  );
}

function InventoryPage() {
  return (
    <motion.div className="page-content" initial={{ opacity: 0, y: 15 }} animate={{ opacity: 1, y: 0 }}>
      <div className="page-heading"><div><div className="eyebrow">OPERATIONS INTELLIGENCE</div><h1>Inventory & demand.</h1><p>A view into simulated stock and replenishment planning.</p></div><div className="heading-decoration">◈</div></div>
      <div className="metrics-grid">
        <Metric label="Forecast horizon" value="30 days" change="Historical baseline" icon={Activity} tone="lime"/>
        <Metric label="Products tracked" value="05" change="Illustrative inventory" icon={Boxes} tone="purple"/>
        <Metric label="Replenishment" value="504" change="Previously calculated units" icon={Package} tone="orange"/>
        <Metric label="Incoming orders" value="170" change="Simulated inbound units" icon={TrendingUp} tone="pink"/>
      </div>
      <div className="inventory-note"><Sparkles/><div><strong>Inventory intelligence is ready to explore.</strong><p>Ask the Business Agent to calculate current replenishment requirements using the inventory and demand tools.</p></div></div>
    </motion.div>
  );
}

function App() {
  const [workspace, setWorkspace] = useState("business");
  const [page, setPage] = useState("overview");
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="app-shell">
      <div className="ambient ambient-one"/><div className="ambient ambient-two"/>
      <Sidebar {...{workspace, setWorkspace, page, setPage, mobileOpen, setMobileOpen}}/>
      <main className="main-area">
        <Header {...{workspace, page, setMobileOpen}}/>
        <AnimatePresence mode="wait">
          {page === "assistant" ? <ChatPage key={workspace + page} workspace={workspace}/> :
           page === "products" ? <ProductPage key={workspace + page}/> :
          page === "trends" ? <TrendPage key={page}/> :
page === "inventory" ? <InventoryPage key={page}/> :
<Overview key={workspace + page} workspace={workspace} setPage={setPage}/>
        }</AnimatePresence>
        <footer className="app-footer"><span>STOCKLINE® · FASHION INTELLIGENCE</span><span>BUILT TO MOVE DIFFERENTLY <span className="footer-star">✳</span></span></footer>
      </main>
    </div>
  );
};

export default App;
