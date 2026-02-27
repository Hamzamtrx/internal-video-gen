import { useState, useEffect, useRef } from "react";
import { ChevronRight, ChevronLeft, Play, Check, Upload, RefreshCw, Download, Mic, Sparkles, Video, Eye, Plus, Zap, FileText, User, Users, Loader2, AlertCircle, Scissors, X, Clock, Music, Image as ImageIcon, Layers, Volume2, Presentation, Film, FolderOpen } from "lucide-react";
import api from "./lib/api";

// Clear old localStorage on version change - runs BEFORE any React components
const APP_VERSION = "v12_movie";
if (typeof window !== "undefined" && localStorage.getItem("mtrx_version") !== APP_VERSION) {
  localStorage.clear();
  localStorage.setItem("mtrx_version", APP_VERSION);
}

const C = {
  bg: "#0A0A0C",
  card: "rgba(255,255,255,0.03)",
  cardHover: "rgba(255,255,255,0.06)",
  cardActive: "rgba(245,158,11,0.08)",
  border: "rgba(255,255,255,0.06)",
  borderHover: "rgba(255,255,255,0.12)",
  borderActive: "rgba(245,158,11,0.3)",
  text: "rgba(255,255,255,0.9)",
  textMuted: "rgba(255,255,255,0.6)",
  textDim: "rgba(255,255,255,0.35)",
  textFaint: "rgba(255,255,255,0.15)",
  amber: "#F59E0B",
  amberDim: "rgba(245,158,11,0.6)",
  amberBg: "rgba(245,158,11,0.15)",
  green: "#10B981",
  greenBg: "rgba(16,185,129,0.15)",
  greenBorder: "rgba(16,185,129,0.25)",
  blue: "#3B82F6",
  blueBg: "rgba(59,130,246,0.15)",
  blueBorder: "rgba(59,130,246,0.25)",
  red: "#EF4444",
  redBg: "rgba(239,68,68,0.15)",
};

const FORMATS = [
  { id: "solo_authority", label: "Solo Authority", desc: "Single expert speaks directly to camera in podcast setting", icon: "🎙️" },
];

const AWARENESS = [
  { id: "unaware", label: "Unaware", desc: "Don't know they have a problem" },
  { id: "problem_aware", label: "Problem Aware", desc: "Know something's wrong" },
  { id: "solution_aware", label: "Solution Aware", desc: "Tried solutions that failed" },
  { id: "most_aware", label: "Most Aware", desc: "Know the category, comparing" },
];

function Btn({ children, onClick, variant = "primary", size = "md", disabled, icon, loading, style: sx }) {
  const base = { display: "inline-flex", alignItems: "center", justifyContent: "center", gap: 8, fontWeight: 600, borderRadius: 12, cursor: disabled || loading ? "default" : "pointer", border: "none", outline: "none", transition: "all 0.2s", opacity: disabled ? 0.35 : 1, pointerEvents: disabled || loading ? "none" : "auto", fontFamily: "inherit" };
  const sizes = { sm: { padding: "6px 14px", fontSize: 12 }, md: { padding: "10px 22px", fontSize: 13 }, lg: { padding: "14px 28px", fontSize: 14 } };
  const variants = { primary: { background: "linear-gradient(135deg, #F59E0B, #EA580C)", color: "#000" }, secondary: { background: "rgba(255,255,255,0.05)", color: "rgba(255,255,255,0.7)", border: "1px solid " + C.border }, ghost: { background: "transparent", color: "rgba(255,255,255,0.4)" } };
  return <button onClick={onClick} disabled={disabled || loading} style={{ ...base, ...sizes[size], ...variants[variant], ...sx }}>{loading ? <Loader2 size={14} style={{ animation: "spin 1s linear infinite" }} /> : icon}{children}</button>;
}

function Card({ children, active, onClick, style: sx }) {
  const [hov, setHov] = useState(false);
  const bg = active ? C.cardActive : hov && onClick ? C.cardHover : C.card;
  const bc = active ? C.borderActive : hov && onClick ? C.borderHover : C.border;
  return (
    <div onClick={onClick} onMouseEnter={() => setHov(true)} onMouseLeave={() => setHov(false)}
      style={{ borderRadius: 16, padding: 16, cursor: onClick ? "pointer" : "default", background: bg, border: "1px solid " + bc, transition: "all 0.25s", boxShadow: active ? "0 0 20px rgba(245,158,11,0.08)" : "none", ...sx }}>
      {children}
    </div>
  );
}

function Badge({ children, color = "amber" }) {
  const m = { amber: { background: C.amberBg, color: C.amber, borderColor: "rgba(245,158,11,0.25)" }, green: { background: C.greenBg, color: C.green, borderColor: C.greenBorder }, blue: { background: C.blueBg, color: C.blue, borderColor: C.blueBorder }, dim: { background: "rgba(255,255,255,0.06)", color: C.textDim, borderColor: "rgba(255,255,255,0.08)" } };
  const s = m[color] || m.amber;
  return <span style={{ padding: "2px 8px", borderRadius: 6, fontSize: 10, fontWeight: 700, border: "1px solid " + s.borderColor, background: s.background, color: s.color }}>{children}</span>;
}

function Label({ children }) {
  return <div style={{ fontSize: 11, fontWeight: 700, color: C.textDim, textTransform: "uppercase", letterSpacing: 2, marginBottom: 16 }}>{children}</div>;
}

function Alert({ type = "error", children }) {
  const colors = { error: { bg: C.redBg, color: C.red }, warning: { bg: C.amberBg, color: C.amber } };
  const c = colors[type];
  return (
    <div style={{ padding: 16, borderRadius: 12, background: c.bg, border: "1px solid " + c.color, display: "flex", alignItems: "center", gap: 12, marginBottom: 24 }}>
      <AlertCircle size={18} color={c.color} />
      <span style={{ fontSize: 13, color: c.color }}>{children}</span>
    </div>
  );
}

function Input({ label, value, onChange, placeholder, multiline }) {
  const style = {
    width: "100%",
    padding: "10px 14px",
    borderRadius: 10,
    border: "1px solid " + C.border,
    background: "rgba(255,255,255,0.03)",
    color: C.text,
    fontSize: 13,
    fontFamily: "inherit",
    outline: "none",
    resize: multiline ? "vertical" : "none",
  };
  return (
    <div style={{ marginBottom: 16 }}>
      <label style={{ display: "block", fontSize: 11, fontWeight: 600, color: C.textDim, marginBottom: 6, textTransform: "uppercase", letterSpacing: 1 }}>{label}</label>
      {multiline ? (
        <textarea value={value} onChange={e => onChange(e.target.value)} placeholder={placeholder} rows={3} style={style} />
      ) : (
        <input type="text" value={value} onChange={e => onChange(e.target.value)} placeholder={placeholder} style={style} />
      )}
    </div>
  );
}

function Modal({ open, onClose, title, children }) {
  if (!open) return null;
  return (
    <div style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.8)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 100 }} onClick={onClose}>
      <div style={{ background: C.bg, border: "1px solid " + C.border, borderRadius: 20, padding: 24, width: 500, maxHeight: "80vh", overflow: "auto" }} onClick={e => e.stopPropagation()}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
          <h2 style={{ fontSize: 18, fontWeight: 700, color: C.text, margin: 0 }}>{title}</h2>
          <button onClick={onClose} style={{ background: "none", border: "none", color: C.textDim, cursor: "pointer", fontSize: 20 }}>&times;</button>
        </div>
        {children}
      </div>
    </div>
  );
}

function AddBrandModal({ open, onClose, onSave, saving }) {
  const [brand, setBrand] = useState("");
  const [product, setProduct] = useState("");
  const [website, setWebsite] = useState("");
  const [price, setPrice] = useState("");
  const [guarantee, setGuarantee] = useState("");
  const [rootCause, setRootCause] = useState("");
  const [ingredients, setIngredients] = useState("");
  const [mechanism, setMechanism] = useState("");

  const handleSave = () => {
    onSave({
      brand,
      product_name: product,
      website,
      price,
      guarantee,
      root_cause: rootCause,
      key_ingredients: ingredients.split(",").map(s => s.trim()).filter(Boolean),
      mechanism,
    });
  };

  return (
    <Modal open={open} onClose={onClose} title="Add New Brand">
      <Input label="Brand Name" value={brand} onChange={setBrand} placeholder="e.g. Primal Queen" />
      <Input label="Product Name" value={product} onChange={setProduct} placeholder="e.g. Beef Organ Supplement" />
      <Input label="Website" value={website} onChange={setWebsite} placeholder="https://..." />
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
        <Input label="Price" value={price} onChange={setPrice} placeholder="$XX.XX" />
        <Input label="Guarantee" value={guarantee} onChange={setGuarantee} placeholder="e.g. 30-day money back" />
      </div>
      <Input label="Root Cause / Problem" value={rootCause} onChange={setRootCause} placeholder="What problem does your product solve?" multiline />
      <Input label="Key Ingredients" value={ingredients} onChange={setIngredients} placeholder="Ingredient 1, Ingredient 2, ..." />
      <Input label="How It Works" value={mechanism} onChange={setMechanism} placeholder="Explain the mechanism..." multiline />
      <div style={{ display: "flex", gap: 12, marginTop: 24 }}>
        <Btn variant="secondary" onClick={onClose} style={{ flex: 1 }}>Cancel</Btn>
        <Btn onClick={handleSave} loading={saving} disabled={!brand || !product} style={{ flex: 1 }}>
          {saving ? "Saving..." : "Save Brand"}
        </Btn>
      </div>
    </Modal>
  );
}

function StepNav({ steps, current, go }) {
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
      {steps.map((s, i) => {
        const a = i === current, d = i < current;
        return (
          <div key={i} style={{ display: "flex", alignItems: "center", gap: 4 }}>
            <button onClick={() => go(i)} style={{ display: "flex", alignItems: "center", gap: 8, padding: "6px 12px", borderRadius: 8, fontSize: 11, fontWeight: 600, border: a ? "1px solid rgba(245,158,11,0.25)" : "none", cursor: "pointer", background: a ? C.amberBg : "transparent", color: a ? C.amber : d ? C.green : C.textDim, fontFamily: "inherit" }}>
              <span style={{ width: 20, height: 20, borderRadius: 20, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 10, fontWeight: 800, background: a ? C.amber : d ? C.greenBg : "transparent", color: a ? "#000" : d ? C.green : C.textDim, border: a ? "none" : d ? "1px solid " + C.greenBorder : "1px solid rgba(255,255,255,0.15)" }}>
                {d ? "\u2713" : i + 1}
              </span>
              {s}
            </button>
            {i < steps.length - 1 && <div style={{ width: 16, height: 1, background: d ? C.greenBorder : C.border }} />}
          </div>
        );
      })}
    </div>
  );
}

// ─── STEPS ───

function S1({ brand, setBrand, format, setFormat, awareness, setAwareness, brands, loadingBrands, onAddBrand, addingBrand, showAddModal, setShowAddModal }) {
  return (
    <div>
      <AddBrandModal
        open={showAddModal}
        onClose={() => setShowAddModal(false)}
        onSave={onAddBrand}
        saving={addingBrand}
      />
      <Label>Select Brand</Label>
      {loadingBrands ? (
        <div style={{ display: "flex", alignItems: "center", gap: 12, padding: 24, color: C.textDim }}>
          <Loader2 size={18} style={{ animation: "spin 1s linear infinite" }} />
          Loading brands...
        </div>
      ) : (
        <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 12, marginBottom: 40 }}>
          {brands.map(b => (
            <Card key={b.id} active={brand === b.id} onClick={() => setBrand(b.id)}>
              <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                <span style={{ fontSize: 28 }}>{b.name === "Primal Queen" ? "\uD83D\uDC51" : "\uD83D\uDCE6"}</span>
                <div>
                  <div style={{ fontSize: 14, fontWeight: 700, color: C.text }}>{b.name}</div>
                  <div style={{ fontSize: 10, color: C.textDim, marginTop: 2 }}>{b.product || b.description}</div>
                </div>
              </div>
            </Card>
          ))}
          <Card onClick={() => setShowAddModal(true)} style={{ borderStyle: "dashed" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 10, color: C.textDim }}>
              <Plus size={18} /><span style={{ fontSize: 13 }}>Add Brand</span>
            </div>
          </Card>
        </div>
      )}
      <Label>Ad Format</Label>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(5, 1fr)", gap: 12, marginBottom: 40 }}>
        {FORMATS.map(f => (
          <Card key={f.id} active={format === f.id} onClick={() => setFormat(f.id)} style={{ textAlign: "center" }}>
            <div style={{ fontSize: 28, marginBottom: 8 }}>{f.icon}</div>
            <div style={{ fontSize: 12, fontWeight: 700, color: C.text }}>{f.label}</div>
            <div style={{ fontSize: 10, color: C.textDim, marginTop: 4 }}>{f.desc}</div>
          </Card>
        ))}
      </div>
      <Label>Audience Awareness</Label>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 12 }}>
        {AWARENESS.map(a => (
          <Card key={a.id} active={awareness === a.id} onClick={() => setAwareness(a.id)}>
            <div style={{ fontSize: 13, fontWeight: 700, color: C.text }}>{a.label}</div>
            <div style={{ fontSize: 10, color: C.textDim, marginTop: 4 }}>{a.desc}</div>
          </Card>
        ))}
      </div>
    </div>
  );
}

function S2({ scenes, setScenes, brand, setBrand, format, setFormat, awareness, setAwareness, scriptId, setScriptId, creators, setCreators, brands, loadingBrands, onAddBrand, addingBrand, showAddModal, setShowAddModal, mode }) {
  const [customScript, setCustomScript] = useState("");
  const [parsingScript, setParsingScript] = useState(false);
  const [uploadingFile, setUploadingFile] = useState(false);
  const [error, setError] = useState(null);
  const [creatorSpec, setCreatorSpec] = useState(null);
  const fileInputRef = useRef(null);
  const [savedScripts, setSavedScripts] = useState([]);
  const [loadingScripts, setLoadingScripts] = useState(false);
  const [showScriptSelector, setShowScriptSelector] = useState(false);

  // Load saved scripts on mount
  useEffect(() => {
    const loadSavedScripts = async () => {
      try {
        const data = await api.listScripts();
        setSavedScripts(data.scripts || []);
      } catch (e) {
        console.error("Failed to load scripts:", e);
      }
    };
    loadSavedScripts();
  }, []);

  // Load a saved script
  const handleLoadScript = async (id) => {
    setLoadingScripts(true);
    try {
      const data = await api.getScript(id);
      setScenes(data.scenes || []);
      setScriptId(id);
      setCreators(data.creators || []);
      setShowScriptSelector(false);
    } catch (e) {
      setError("Failed to load script: " + e.message);
    } finally {
      setLoadingScripts(false);
    }
  };

  const handleParseCustomScript = async () => {
    if (!customScript.trim()) return;
    setParsingScript(true);
    setError(null);
    try {
      const result = await api.parseScript({ script: customScript, brandId: "custom" });
      setScenes(result.scenes);
      setScriptId(result.id || `custom_${Date.now()}`);
      if (result.creator_spec) setCreatorSpec(result.creator_spec);
      // Add default roles to creators based on scene styles
      const hasUgcScenes = result.scenes?.some(s => s.style === "ugc");
      const creatorsWithRoles = (result.creators || (result.creator_spec ? [result.creator_spec] : [])).map((c, i) => ({
        ...c,
        role: c.role || (hasUgcScenes && i === 0 ? "ugc" : "podcast"),
      }));
      setCreators(creatorsWithRoles);
    } catch (e) {
      setError(e.message);
    } finally {
      setParsingScript(false);
    }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    // Check file type
    const validTypes = ['.docx', '.pdf', '.txt'];
    const ext = file.name.toLowerCase().slice(file.name.lastIndexOf('.'));
    if (!validTypes.includes(ext)) {
      setError("Please upload a .docx, .pdf, or .txt file");
      return;
    }

    setUploadingFile(true);
    setError(null);

    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('brand_id', 'custom');

      const response = await fetch('/api/scripts/upload', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const err = await response.json();
        throw new Error(err.detail || 'Upload failed');
      }

      const result = await response.json();
      setScenes(result.scenes);
      setScriptId(result.script_id);
      if (result.creator_spec) setCreatorSpec(result.creator_spec);
      // Add default roles to creators based on scene styles
      const hasUgcScenes = result.scenes?.some(s => s.style === "ugc");
      const creatorsWithRoles = (result.creators || (result.creator_spec ? [result.creator_spec] : [])).map((c, i) => ({
        ...c,
        role: c.role || (hasUgcScenes && i === 0 ? "ugc" : "podcast"),
      }));
      setCreators(creatorsWithRoles);
    } catch (e) {
      setError(e.message);
    } finally {
      setUploadingFile(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleStartOver = () => {
    setScenes([]);
    setCustomScript("");
    setCreatorSpec(null);
    setCreators([]);
    setError(null);
  };

  // If we have scenes, show the script review
  if (scenes.length > 0) {
    return (
      <div>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 24 }}>
          <div>
            <div style={{ fontSize: 11, color: C.textDim, textTransform: "uppercase", letterSpacing: 1, marginBottom: 4 }}>Script Ready</div>
            <div style={{ fontSize: 18, fontWeight: 700, color: C.text }}>{scenes.length} Scenes</div>
            {scriptId && <div style={{ fontSize: 10, color: C.textFaint, marginTop: 2 }}>{scriptId}</div>}
          </div>
          <div style={{ display: "flex", gap: 8 }}>
            <Btn variant="secondary" size="sm" icon={<FolderOpen size={12} />} onClick={() => setShowScriptSelector(true)}>Load Script</Btn>
            <Btn variant="ghost" size="sm" icon={<RefreshCw size={12} />} onClick={handleStartOver}>Start Over</Btn>
          </div>
        </div>

        {/* Script Selector Modal */}
        {showScriptSelector && (
          <div style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.7)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 1000 }} onClick={() => setShowScriptSelector(false)}>
            <div style={{ background: C.bg, borderRadius: 16, padding: 24, width: 500, maxHeight: "70vh", overflow: "auto" }} onClick={e => e.stopPropagation()}>
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 16 }}>
                <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700 }}>Saved Scripts</h3>
                <button onClick={() => setShowScriptSelector(false)} style={{ background: "none", border: "none", color: C.textDim, cursor: "pointer", fontSize: 18 }}>&times;</button>
              </div>
              {savedScripts.length === 0 ? (
                <div style={{ color: C.textDim, fontSize: 13, padding: 20, textAlign: "center" }}>No saved scripts found</div>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                  {savedScripts.map(script => (
                    <div
                      key={script.id}
                      onClick={() => handleLoadScript(script.id)}
                      style={{
                        padding: 12,
                        borderRadius: 8,
                        border: "1px solid " + (script.id === scriptId ? C.green : C.border),
                        background: script.id === scriptId ? "rgba(16,185,129,0.1)" : C.card,
                        cursor: "pointer",
                        transition: "all 0.15s",
                      }}
                    >
                      <div style={{ fontSize: 13, fontWeight: 600, color: C.text, marginBottom: 4 }}>{script.title || script.id}</div>
                      <div style={{ fontSize: 11, color: C.textDim }}>{script.scenes || "?"} scenes &bull; {script.format || "unknown"}</div>
                    </div>
                  ))}
                </div>
              )}
              {loadingScripts && <div style={{ marginTop: 12, fontSize: 12, color: C.amber }}>Loading...</div>}
            </div>
          </div>
        )}

        {/* Characters/Avatars Section */}
        <div style={{ marginBottom: 20 }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
            <div style={{ fontSize: 11, color: C.amber, fontWeight: 700, textTransform: "uppercase", letterSpacing: 1 }}>
              Characters / Avatars
            </div>
            <button
              onClick={() => {
                const newCreator = {
                  id: `creator_${creators.length + 1}`,
                  name: `Person ${creators.length + 1}`,
                  role: creators.length === 0 ? "ugc" : "podcast",
                  gender: "female",
                  age: "mid 30s",
                  ethnicity: "",
                  raw_description: "Click to edit description...",
                };
                setCreators([...creators, newCreator]);
              }}
              style={{
                padding: "4px 10px",
                fontSize: 10,
                fontWeight: 600,
                border: "none",
                borderRadius: 4,
                cursor: "pointer",
                background: C.amber,
                color: "#000",
              }}
            >
              + Add Character
            </button>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: creators.length > 1 ? "1fr 1fr" : "1fr", gap: 12 }}>
            {creators.map((creator, i) => (
              <Card key={i} style={{ padding: 16, borderLeft: mode === "stage" ? "3px solid #EC4899" : creator.role === "ugc" ? "3px solid #F59E0B" : "3px solid #10B981" }}>
                <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
                  <div style={{
                    width: 28, height: 28, borderRadius: 14,
                    background: mode === "stage" ? "#EC4899" : creator.role === "ugc" ? "#F59E0B" : "#10B981",
                    display: "flex", alignItems: "center", justifyContent: "center",
                    fontSize: 11, fontWeight: 700, color: "#fff"
                  }}>
                    {i + 1}
                  </div>
                  <div style={{ flex: 1 }}>
                    <input
                      value={creator.name || `Person ${i + 1}`}
                      onChange={(e) => {
                        const updated = [...creators];
                        updated[i] = { ...updated[i], name: e.target.value };
                        setCreators(updated);
                      }}
                      style={{
                        fontSize: 12, fontWeight: 700, color: C.text,
                        background: "transparent", border: "none", outline: "none",
                        width: "100%",
                      }}
                    />
                    <div style={{ fontSize: 10, color: C.textDim }}>
                      {creator.gender}, {creator.age}{creator.ethnicity ? `, ${creator.ethnicity}` : ''}
                    </div>
                  </div>
                  <button
                    onClick={() => {
                      // For stage mode, don't toggle - all creators are stage presenters
                      if (mode === "stage") return;
                      const updated = [...creators];
                      const newRole = creator.role === "ugc" ? "podcast" : "ugc";
                      console.log(`[TOGGLE] Changing creator ${i} role from ${creator.role} to ${newRole}`);
                      updated[i] = { ...updated[i], role: newRole };
                      setCreators(updated);
                      console.log("[TOGGLE] Updated creators:", updated);
                    }}
                    style={{
                      padding: "4px 8px",
                      fontSize: 9,
                      fontWeight: 600,
                      border: "none",
                      borderRadius: 4,
                      cursor: mode === "stage" ? "default" : "pointer",
                      background: mode === "stage" ? "#EC4899" : creator.role === "ugc" ? "#F59E0B" : "#10B981",
                      color: "#fff",
                    }}
                  >
                    {mode === "stage" ? "Stage" : creator.role === "ugc" ? "UGC" : "Podcast"}
                  </button>
                  {creators.length > 1 && (
                    <button
                      onClick={() => {
                        const updated = creators.filter((_, idx) => idx !== i);
                        setCreators(updated);
                      }}
                      style={{
                        padding: "4px 8px",
                        fontSize: 9,
                        fontWeight: 600,
                        border: "none",
                        borderRadius: 4,
                        cursor: "pointer",
                        background: "transparent",
                        color: "#EF4444",
                      }}
                    >
                      Delete
                    </button>
                  )}
                </div>
                <div
                  contentEditable
                  suppressContentEditableWarning
                  onBlur={(e) => {
                    const updated = [...creators];
                    updated[i] = { ...updated[i], raw_description: e.target.innerText };
                    setCreators(updated);
                  }}
                  style={{
                    fontSize: 12, color: C.textMuted, lineHeight: 1.5,
                    background: C.card, padding: 8, borderRadius: 6,
                    outline: "none", minHeight: 40,
                  }}
                >
                  {creator.raw_description || `${creator.clothing ? creator.clothing + ". " : ""}${creator.hair ? "Hair: " + creator.hair + ". " : ""}${creator.expression ? creator.expression : ""}`}
                </div>
              </Card>
            ))}
          </div>
        </div>

        {/* Add Hook Button */}
        <div style={{ display: "flex", gap: 8, marginBottom: 16 }}>
          {mode !== "stage" && (
            <Btn
              size="sm"
              variant="secondary"
              onClick={() => {
                const newHook = {
                  scene_number: 0,
                  dialogue: "New hook - click to edit",
                  speaker: "Expert",
                  emotion: "urgent",
                  style: "ugc",
                  scene_type: "hook",
                };
                // Insert at beginning
                const updated = [newHook, ...scenes].map((s, i) => ({ ...s, scene_number: i + 1 }));
                setScenes(updated);
              }}
            >
              + Add UGC Hook
            </Btn>
          )}
          <Btn
            size="sm"
            variant="secondary"
            onClick={() => {
              const newScene = {
                scene_number: scenes.length + 1,
                dialogue: "New scene - click to edit",
                speaker: "Expert",
                emotion: "confident",
                style: mode === "stage" ? "stage" : "podcast",
                scene_type: "main",
              };
              setScenes([...scenes, newScene]);
            }}
          >
            + Add {mode === "stage" ? "Stage Scene" : "Scene"}
          </Btn>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          {scenes.map((scene, i) => (
            <Card key={i} style={{ padding: 16, borderLeft: mode === "stage" ? "3px solid #EC4899" : scene.style === "ugc" ? "3px solid #F59E0B" : "3px solid #10B981" }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8, flexWrap: "wrap" }}>
                <div style={{ width: 24, height: 24, borderRadius: 12, background: mode === "stage" ? "#EC4899" : scene.style === "ugc" ? "#F59E0B" : "#10B981", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 11, fontWeight: 700, color: "#fff" }}>{i + 1}</div>
                {/* Character selector */}
                <select
                  value={scene.speaker_id || scene.speaker || ""}
                  onChange={(e) => {
                    const updated = [...scenes];
                    const selectedCreator = creators.find(c => c.id === e.target.value || c.name === e.target.value);
                    // Auto-set style based on creator's role
                    const newStyle = selectedCreator?.role === "ugc" ? "ugc" : "podcast";
                    updated[i] = {
                      ...updated[i],
                      speaker: selectedCreator?.name || e.target.value,
                      speaker_id: selectedCreator?.id || e.target.value,
                      style: newStyle,
                      scene_type: newStyle === "ugc" ? "hook" : "main",
                    };
                    setScenes(updated);
                  }}
                  style={{
                    padding: "4px 8px",
                    fontSize: 10,
                    fontWeight: 600,
                    background: C.card,
                    color: C.text,
                    border: "1px solid " + C.border,
                    borderRadius: 4,
                    cursor: "pointer",
                    outline: "none",
                  }}
                >
                  {creators.length === 0 ? (
                    <option value="Expert">Expert</option>
                  ) : (
                    creators.map((c, idx) => (
                      <option key={idx} value={c.id || c.name}>
                        {c.name || `Person ${idx + 1}`} ({mode === "stage" ? "Stage" : c.role === "ugc" ? "UGC" : "Podcast"})
                      </option>
                    ))
                  )}
                </select>
                <Badge>{scene.emotion || "confident"}</Badge>
                {/* Style toggle - click to switch */}
                <div style={{ marginLeft: "auto", display: "flex", gap: 4 }}>
                  <button
                    onClick={() => {
                      // For stage mode, don't toggle - all scenes are stage scenes
                      if (mode === "stage") return;
                      const updated = [...scenes];
                      // Toggle between ugc and podcast
                      const newStyle = scene.style === "ugc" ? "podcast" : "ugc";
                      updated[i] = { ...updated[i], style: newStyle, scene_type: newStyle === "ugc" ? "hook" : "main" };
                      setScenes(updated);
                    }}
                    style={{
                      padding: "4px 10px",
                      fontSize: 10,
                      fontWeight: 600,
                      border: "none",
                      borderRadius: 4,
                      cursor: mode === "stage" ? "default" : "pointer",
                      background: mode === "stage" ? "#EC4899" : scene.style === "ugc" ? "#F59E0B" : "#10B981",
                      color: "#fff",
                    }}
                  >
                    {mode === "stage" ? "Stage" : scene.style === "ugc" ? "UGC Hook" : "Podcast"}
                  </button>
                  <button
                    onClick={() => {
                      if (scenes.length <= 1) return;
                      const updated = scenes.filter((_, idx) => idx !== i).map((s, idx) => ({ ...s, scene_number: idx + 1 }));
                      setScenes(updated);
                    }}
                    style={{
                      padding: "4px 8px",
                      fontSize: 10,
                      fontWeight: 600,
                      border: "none",
                      borderRadius: 4,
                      cursor: scenes.length <= 1 ? "not-allowed" : "pointer",
                      background: "transparent",
                      color: scenes.length <= 1 ? C.textDim : "#EF4444",
                      opacity: scenes.length <= 1 ? 0.5 : 1,
                    }}
                    title="Delete scene"
                  >
                    Delete
                  </button>
                </div>
              </div>
              <div
                contentEditable
                suppressContentEditableWarning
                onBlur={(e) => {
                  const updated = [...scenes];
                  updated[i] = { ...updated[i], dialogue: e.target.innerText };
                  setScenes(updated);
                }}
                style={{
                  width: "100%",
                  minHeight: 60,
                  padding: 12,
                  fontSize: 13,
                  color: C.text,
                  background: C.card,
                  border: "1px solid " + C.border,
                  borderRadius: 6,
                  lineHeight: 1.6,
                  fontFamily: "inherit",
                  outline: "none",
                  whiteSpace: "pre-wrap",
                }}
              >{scene.dialogue}</div>
            </Card>
          ))}
        </div>
      </div>
    );
  }

  // Show script input form
  return (
    <div>
      {error && <Alert style={{ marginBottom: 20 }}>{error}</Alert>}

      {/* File Upload */}
      {/* Load Saved Script */}
      {savedScripts.length > 0 && (
        <div style={{ marginBottom: 32 }}>
          <Label>Load Saved Script</Label>
          <div style={{ fontSize: 12, color: C.textDim, marginBottom: 12 }}>
            Continue working on a previously saved script
          </div>
          <Btn
            variant="secondary"
            size="md"
            icon={<FolderOpen size={14} />}
            onClick={() => setShowScriptSelector(true)}
            style={{ width: "100%" }}
          >
            Browse {savedScripts.length} Saved Script{savedScripts.length !== 1 ? "s" : ""}
          </Btn>
        </div>
      )}

      {/* Script Selector Modal (for empty state) */}
      {showScriptSelector && scenes.length === 0 && (
        <div style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.7)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 1000 }} onClick={() => setShowScriptSelector(false)}>
          <div style={{ background: C.bg, borderRadius: 16, padding: 24, width: 500, maxHeight: "70vh", overflow: "auto" }} onClick={e => e.stopPropagation()}>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 16 }}>
              <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700 }}>Saved Scripts</h3>
              <button onClick={() => setShowScriptSelector(false)} style={{ background: "none", border: "none", color: C.textDim, cursor: "pointer", fontSize: 18 }}>&times;</button>
            </div>
            {savedScripts.length === 0 ? (
              <div style={{ color: C.textDim, fontSize: 13, padding: 20, textAlign: "center" }}>No saved scripts found</div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {savedScripts.map(script => (
                  <div
                    key={script.id}
                    onClick={() => handleLoadScript(script.id)}
                    style={{
                      padding: 12,
                      borderRadius: 8,
                      border: "1px solid " + C.border,
                      background: C.card,
                      cursor: "pointer",
                      transition: "all 0.15s",
                    }}
                  >
                    <div style={{ fontSize: 13, fontWeight: 600, color: C.text, marginBottom: 4 }}>{script.title || script.id}</div>
                    <div style={{ fontSize: 11, color: C.textDim }}>{script.scenes || "?"} scenes &bull; {script.format || "unknown"}</div>
                  </div>
                ))}
              </div>
            )}
            {loadingScripts && <div style={{ marginTop: 12, fontSize: 12, color: C.amber }}>Loading...</div>}
          </div>
        </div>
      )}

      <div style={{ marginBottom: 32 }}>
        <Label>Upload Script Document</Label>
        <div style={{ fontSize: 12, color: C.textDim, marginBottom: 12 }}>
          Upload a Word (.docx), PDF, or text file. Use [CREATOR] and [DIALOGUE] markers for best results.
        </div>
        <input
          ref={fileInputRef}
          type="file"
          accept=".docx,.pdf,.txt"
          onChange={handleFileUpload}
          style={{ display: "none" }}
        />
        <Btn
          variant="secondary"
          size="md"
          icon={uploadingFile ? <Loader2 size={14} style={{ animation: "spin 1s linear infinite" }} /> : <Upload size={14} />}
          onClick={() => fileInputRef.current?.click()}
          disabled={uploadingFile}
          style={{ width: "100%" }}
        >
          {uploadingFile ? "Uploading..." : "Upload Document (.docx, .pdf, .txt)"}
        </Btn>
      </div>

      <div style={{ display: "flex", alignItems: "center", gap: 16, marginBottom: 32 }}>
        <div style={{ flex: 1, height: 1, background: C.border }} />
        <span style={{ fontSize: 11, color: C.textDim, textTransform: "uppercase", letterSpacing: 1 }}>or paste below</span>
        <div style={{ flex: 1, height: 1, background: C.border }} />
      </div>

      {/* Text Input */}
      <div style={{ marginBottom: 24 }}>
        <Label>Paste Your Script</Label>
        <div style={{ fontSize: 12, color: C.textDim, marginBottom: 12 }}>
          Each paragraph becomes a scene. Optionally include [CREATOR] and [DIALOGUE] sections.
        </div>
        <textarea
          value={customScript}
          onChange={(e) => setCustomScript(e.target.value)}
          placeholder={`[CREATOR]
Female, mid-30s, warm honey blonde hair, professional but approachable

[DIALOGUE]
Scene 1: "Your ponytail used to take three wraps. Now it takes five. That's not aging."

Scene 2: "I've been treating women's hormones for fifteen years. The ones with thinning hair? They're not sick. They're empty."

Scene 3: "Biotin doesn't fix it. Collagen doesn't fix it. Your body isn't short on one ingredient..."

(Or just paste paragraphs - each becomes a scene)`}
          style={{
            width: "100%",
            minHeight: 280,
            padding: 16,
            borderRadius: 12,
            border: "1px solid " + C.border,
            background: "rgba(0,0,0,0.4)",
            color: "#fff",
            fontSize: 13,
            lineHeight: 1.7,
            resize: "vertical",
            fontFamily: "inherit",
            outline: "none"
          }}
        />
      </div>

      <div style={{ display: "flex", justifyContent: "center" }}>
        <Btn
          onClick={handleParseCustomScript}
          size="lg"
          icon={parsingScript ? <Loader2 size={16} style={{ animation: "spin 1s linear infinite" }} /> : <FileText size={16} />}
          disabled={!customScript.trim() || parsingScript}
        >
          {parsingScript ? "Parsing Script..." : "Use This Script"}
        </Btn>
      </div>
    </div>
  );
}

function S3({ avatar, setAvatar, hostAvatar, setHostAvatar, avatars, loadingAvatars, onGenerateAvatar, generatingAvatar, onUploadAvatar, uploadingAvatar, creators, mode, preapprovedAvatars, onRefreshAvatars }) {
  const [regenModal, setRegenModal] = useState(null); // { avatarId, role, creatorIndex }
  const [regenNotes, setRegenNotes] = useState("");
  const [regenerating, setRegenerating] = useState(false);

  const handleFileSelect = (e) => {
    const file = e.target.files?.[0];
    if (file) {
      onUploadAvatar(file);
    }
    // Reset input so same file can be selected again
    e.target.value = '';
  };

  const handleRegenerate = async () => {
    if (!regenModal) return;
    setRegenerating(true);
    try {
      const creator = creators?.[regenModal.creatorIndex] || {};
      const formatType = mode === "debate" ? "debate" : mode === "stage" ? "stage" : mode === "animated" ? "animated" : "podcast";
      const result = await api.regenerateSingleAvatar({
        creator,
        role: regenModal.role,
        formatType,
        notes: regenNotes,
      });
      if (result.success && result.avatar) {
        // Refresh avatar list
        if (onRefreshAvatars) onRefreshAvatars();
        // Auto-select the new avatar
        if (regenModal.role === "guest") {
          setAvatar(result.avatar.id);
        } else if (regenModal.role === "host") {
          setHostAvatar(result.avatar.id);
        } else {
          setAvatar(result.avatar.id);
        }
      }
    } catch (err) {
      console.error("Regeneration failed:", err);
    } finally {
      setRegenerating(false);
      setRegenModal(null);
      setRegenNotes("");
    }
  };

  const isPodcast = creators && creators.length >= 2;
  const isAnimated = mode === "animated";
  const isDebate = mode === "debate";
  const isStage = mode === "stage";
  const formatLabel = isDebate ? "Debate" : isStage ? "Stage" : "Podcast";

  // Filter avatars by mode - only show relevant style avatars
  // IMPORTANT: Use startsWith to match format prefix, not includes
  const filteredAvatars = avatars.filter(a => {
    const id = a.id.toLowerCase();

    if (isDebate) {
      // Debate mode: show ONLY debate-prefixed avatars (exclude crowd reactions)
      // Format: debate_guest_*, debate_host_*
      return id.startsWith('debate_') && !id.includes('_crowd_');
    }

    if (isStage) {
      // Stage mode: show ONLY stage-prefixed avatars (blue backdrop, keynote style)
      // Format: stage_guest_*, stage_host_*, stage_solo_*
      return id.startsWith('stage_');
    }

    if (isAnimated) {
      // Animated mode: show ONLY animated-prefixed avatars
      // Format: animated_*, or preapproved animated avatars
      return id.startsWith('animated_') || id.startsWith('animated');
    }

    // Real/podcast mode: show podcast-prefixed OR legacy nano_* avatars
    // Exclude stage_, debate_, animated_ prefixed avatars
    return id.startsWith('podcast_') || id.startsWith('nano_') || id.startsWith('real_') ||
           (!id.startsWith('stage_') && !id.startsWith('debate_') && !id.startsWith('animated_'));
  });

  // Further filter avatars by role for podcast mode
  // UGC avatars: selfie style - contain '_ugc_' or 'ugc_' in the id
  // Podcast avatars: studio style with mic - real_podcast_*, podcast_host_*, podcast_guest_*
  const ugcAvatars = filteredAvatars.filter(a => {
    const id = a.id.toLowerCase();
    // Only show UGC-style avatars (selfie, no mic)
    return id.includes('_ugc_') || id.startsWith('ugc_') || id.startsWith('test_ugc_');
  });

  const podcastAvatars = filteredAvatars.filter(a => {
    const id = a.id.toLowerCase();
    // For debate/stage mode, show all filtered avatars (they're already filtered by prefix)
    if (isDebate || isStage) {
      return !id.includes('_ugc_');  // Just exclude UGC variants
    }
    // Only show real podcast avatars (with mic, studio background)
    // Must have real_ or podcast_ prefix AND contain _podcast_, _host_, _guest_
    // Exclude UGC, animated (blue bg), debate (audience bg), nano_ legacy
    const isRealPodcast = (id.startsWith('real_') || id.startsWith('podcast_'))
                          && (id.includes('_podcast_') || id.includes('_host_') || id.includes('_guest_'))
                          && !id.includes('_ugc_');
    return isRealPodcast;
  });

  // Crowd reaction avatars (for debate mode)
  const crowdAvatars = avatars.filter(a => a.id.toLowerCase().includes('_crowd_'));

  // State for selected crowd avatars
  const [selectedCrowd, setSelectedCrowd] = useState([]);
  const [generatingCrowd, setGeneratingCrowd] = useState(false);
  const [crowdDescription, setCrowdDescription] = useState("");
  const [crowdReaction, setCrowdReaction] = useState("nodding");

  // Generate crowd reaction
  const handleGenerateCrowd = async (reaction = "thinking") => {
    setGeneratingCrowd(true);
    try {
      // Parse description for gender/age or use defaults
      const desc = crowdDescription.toLowerCase();
      let gender = desc.includes("female") || desc.includes("woman") ? "female" : desc.includes("male") || desc.includes("man") ? "male" : ["female", "male"][Math.floor(Math.random() * 2)];

      // Parse age - check for specific ages first, then decades
      let age = "late 20s"; // default
      const ageMatch = desc.match(/(\d{1,2})\s*(years?\s*old|yo|,|\s)/);
      if (ageMatch) {
        const ageNum = parseInt(ageMatch[1]);
        if (ageNum >= 60) age = `${ageNum} years old`;
        else if (ageNum >= 50) age = "early 50s";
        else if (ageNum >= 40) age = "early 40s";
        else if (ageNum >= 30) age = "mid 30s";
        else if (ageNum >= 20) age = "late 20s";
        else age = `${ageNum} years old`;
      } else if (desc.includes("60s") || desc.includes("65") || desc.includes("elderly") || desc.includes("senior")) {
        age = "mid 60s";
      } else if (desc.includes("50s")) {
        age = "early 50s";
      } else if (desc.includes("40s")) {
        age = "early 40s";
      } else if (desc.includes("30s")) {
        age = "mid 30s";
      } else if (desc.includes("20s")) {
        age = "late 20s";
      }

      // Get selected debate avatar URLs for style reference
      const referenceUrls = [];
      if (avatar) {
        const av = avatars.find(a => a.id === avatar);
        if (av?.url) referenceUrls.push(av.url);
      }
      if (hostAvatar) {
        const av = avatars.find(a => a.id === hostAvatar);
        if (av?.url) referenceUrls.push(av.url);
      }

      const res = await fetch("/api/avatars/generate-crowd", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          gender,
          age,
          reaction,
          description: crowdDescription,
          reference_urls: referenceUrls,
        }),
      });
      if (res.ok) {
        onRefreshAvatars?.();
      }
    } catch (e) {
      console.error("Failed to generate crowd:", e);
    } finally {
      setGeneratingCrowd(false);
    }
  };

  // Debug logging
  console.log("[S3 DEBUG] mode:", mode, "isAnimated:", isAnimated, "preapprovedAvatars:", preapprovedAvatars?.length, "filteredAvatars:", filteredAvatars.length, "ugcAvatars:", ugcAvatars.length, "podcastAvatars:", podcastAvatars.length, "crowdAvatars:", crowdAvatars.length);

  return (
    <div>
      <input
        type="file"
        accept="image/*"
        id="avatar-upload-input"
        style={{ display: "none" }}
        onChange={handleFileSelect}
      />

      {/* Pre-approved Animated Avatars (only in animated mode) */}
      {isAnimated && preapprovedAvatars && preapprovedAvatars.length > 0 && (
        <div style={{ marginBottom: 32, padding: 20, background: "linear-gradient(135deg, rgba(139,92,246,0.15), rgba(139,92,246,0.05))", borderRadius: 16, border: "2px solid rgba(139,92,246,0.4)" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 20 }}>
            <div style={{ width: 40, height: 40, borderRadius: 10, background: "#8B5CF6", display: "flex", alignItems: "center", justifyContent: "center" }}>
              <Check size={20} color="#fff" />
            </div>
            <div>
              <div style={{ fontSize: 16, fontWeight: 800, color: "#fff" }}>Pre-approved Animated Avatars</div>
              <div style={{ fontSize: 12, color: "rgba(139,92,246,0.9)" }}>HeyGen validated • Ready for lip-sync videos</div>
            </div>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 16 }}>
            {preapprovedAvatars.filter(a => a.heygen_id).map(a => (
              <Card key={a.id} active={avatar === a.id} onClick={() => setAvatar(a.id)} style={{ padding: 0, overflow: "hidden", border: avatar === a.id ? "3px solid #8B5CF6" : "2px solid rgba(139,92,246,0.3)", background: avatar === a.id ? "rgba(139,92,246,0.2)" : "rgba(0,0,0,0.3)" }}>
                <div style={{ aspectRatio: "9/16", background: "linear-gradient(180deg, rgba(139,92,246,0.2), rgba(30,30,30,0.8))", display: "flex", alignItems: "center", justifyContent: "center", position: "relative" }}>
                  {a.url ? (
                    <img src={`${a.url}?t=${a.mtime || Date.now()}`} alt={a.id} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                  ) : (
                    <div style={{ width: 72, height: 72, borderRadius: 36, background: "rgba(255,255,255,0.05)", border: "1px solid " + C.border, display: "flex", alignItems: "center", justifyContent: "center" }}>
                      <User size={28} color="rgba(255,255,255,0.15)" />
                    </div>
                  )}
                  {avatar === a.id && <div style={{ position: "absolute", top: 8, right: 8, width: 28, height: 28, borderRadius: 14, background: "#8B5CF6", display: "flex", alignItems: "center", justifyContent: "center" }}><Check size={14} color="#fff" /></div>}
                  <div style={{ position: "absolute", bottom: 8, left: 8, padding: "4px 8px", background: "rgba(139,92,246,0.9)", borderRadius: 6, fontSize: 9, fontWeight: 700, color: "#fff", textTransform: "uppercase" }}>Verified</div>
                </div>
                <div style={{ padding: 12 }}>
                  <div style={{ fontSize: 13, fontWeight: 700, color: "#fff" }}>{a.id.replace(/_/g, ' ')}</div>
                  <div style={{ fontSize: 10, color: "rgba(139,92,246,0.8)", marginTop: 2 }}>HeyGen Ready</div>
                </div>
              </Card>
            ))}
          </div>
        </div>
      )}

      {/* Divider and header for other avatars */}
      {isAnimated && preapprovedAvatars && preapprovedAvatars.length > 0 && (
        <div style={{ marginBottom: 20 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
            <div style={{ flex: 1, height: 1, background: C.border }} />
            <div style={{ fontSize: 11, color: C.textDim, textTransform: "uppercase", letterSpacing: 1, fontWeight: 600 }}>Other Avatars (May need HeyGen validation)</div>
            <div style={{ flex: 1, height: 1, background: C.border }} />
          </div>
        </div>
      )}

      {/* Show creator descriptions from parsed script */}
      {creators && creators.length > 0 && (
        <div style={{ marginBottom: 20 }}>
          <div style={{ fontSize: 11, color: C.amber, fontWeight: 700, textTransform: "uppercase", letterSpacing: 1, marginBottom: 12 }}>
            {isPodcast ? `${formatLabel} Creators (2 Avatars)` : "Creator Description"}
          </div>
          <div style={{ display: "grid", gridTemplateColumns: isPodcast ? "1fr 1fr" : "1fr", gap: 12 }}>
            {creators.slice(0, 2).map((creator, i) => (
              <Card key={i} style={{ padding: 16 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
                  <div style={{ width: 28, height: 28, borderRadius: 14, background: C.amberBg, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 11, fontWeight: 700, color: C.amber }}>
                    {i + 1}
                  </div>
                  <div style={{ flex: 1 }}>
                    <div style={{ fontSize: 12, fontWeight: 700, color: C.text }}>
                      {creator.name || `Person ${i + 1}`} ({mode === "debate" ? "Debate" : mode === "stage" ? "Stage" : creator.role === "ugc" ? "UGC" : "Podcast"})
                    </div>
                    <div style={{ fontSize: 10, color: C.textDim }}>
                      {creator.gender}, {creator.age}{creator.ethnicity ? `, ${creator.ethnicity}` : ''}
                    </div>
                  </div>
                  {mode && mode !== "real" && mode !== "podcast" && (
                    <Badge color="amber" style={{ fontSize: 9, textTransform: "uppercase" }}>
                      {mode}
                    </Badge>
                  )}
                </div>
                <div style={{ fontSize: 12, color: C.textMuted, lineHeight: 1.5 }}>
                  {creator.raw_description || `${creator.clothing ? creator.clothing + ". " : ""}${creator.hair ? "Hair: " + creator.hair + ". " : ""}${creator.expression ? creator.expression : ""}`}
                </div>
              </Card>
            ))}
          </div>
        </div>
      )}

      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
        <Label>{isPodcast ? `Generate ${formatLabel} Avatars` : "Choose Avatar"}</Label>
        <Btn variant="secondary" size="sm" icon={<RefreshCw size={12} />} onClick={onGenerateAvatar} loading={generatingAvatar}>
          {generatingAvatar ? "Generating..." : isPodcast ? "Regenerate Both" : "Regenerate"}
        </Btn>
      </div>
      <div style={{ fontSize: 11, color: C.textDim, marginBottom: 20, padding: "8px 12px", background: "rgba(255,255,255,0.03)", borderRadius: 8, border: "1px solid rgba(255,255,255,0.06)" }}>
        <RefreshCw size={10} style={{ display: "inline", marginRight: 6, verticalAlign: "middle" }} />
        Not happy with the avatar? Click Regenerate to create new variations based on the creator description above.
      </div>
      {generatingAvatar && isPodcast ? (
        <div style={{ padding: 32, textAlign: "center", background: "rgba(139,92,42,0.08)", borderRadius: 16, border: "1px solid rgba(139,92,42,0.2)" }}>
          <Loader2 size={32} color={C.amber} style={{ animation: "spin 1s linear infinite", margin: "0 auto 16px" }} />
          <div style={{ fontSize: 16, fontWeight: 700, color: C.text, marginBottom: 8 }}>Generating {formatLabel} Avatars</div>
          <div style={{ fontSize: 13, color: C.textDim }}>Creating avatars for {creators.map(c => c.name || c.role || "Person").join(" and ")} via Nano Banana Pro...</div>
          <div style={{ fontSize: 11, color: C.textFaint, marginTop: 12 }}>This may take 1-2 minutes</div>
        </div>
      ) : generatingAvatar ? (
        <div style={{ padding: 32, textAlign: "center", background: "rgba(139,92,42,0.08)", borderRadius: 16, border: "1px solid rgba(139,92,42,0.2)" }}>
          <Loader2 size={32} color={C.amber} style={{ animation: "spin 1s linear infinite", margin: "0 auto 16px" }} />
          <div style={{ fontSize: 16, fontWeight: 700, color: C.text, marginBottom: 8 }}>Generating Avatar</div>
          <div style={{ fontSize: 13, color: C.textDim }}>Creating avatar via Nano Banana Pro...</div>
        </div>
      ) : loadingAvatars ? (
        <div style={{ display: "flex", alignItems: "center", gap: 12, padding: 24, color: C.textDim }}>
          <Loader2 size={18} style={{ animation: "spin 1s linear infinite" }} />
          Loading avatars...
        </div>
      ) : isPodcast ? (
        /* Two avatar grids for podcast - Guest and Host */
        <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
          {/* Person 1 Avatar Selection */}
          <div>
            <div style={{ fontSize: 12, fontWeight: 700, color: isStage ? "#EC4899" : creators?.[0]?.role === "ugc" ? "#F59E0B" : "#10B981", marginBottom: 12, display: "flex", alignItems: "center", gap: 8 }}>
              <span style={{ width: 20, height: 20, borderRadius: 10, background: isStage ? "#EC4899" : creators?.[0]?.role === "ugc" ? "#F59E0B" : "#10B981", color: "#fff", display: "inline-flex", alignItems: "center", justifyContent: "center", fontSize: 10 }}>1</span>
              Select {isStage ? "Stage" : creators?.[0]?.role === "ugc" ? "UGC" : formatLabel} Avatar ({creators?.[0]?.name || "Person 1"})
              {avatar && <Check size={14} color={C.green} />}
            </div>
            {(isStage ? podcastAvatars : creators?.[0]?.role === "ugc" ? ugcAvatars : podcastAvatars).length === 0 ? (
              <div style={{ padding: 24, textAlign: "center", background: "rgba(255,255,255,0.03)", borderRadius: 12, border: "1px dashed rgba(255,255,255,0.1)" }}>
                <div style={{ fontSize: 12, color: C.textDim, marginBottom: 8 }}>
                  No {isStage ? "Stage" : creators?.[0]?.role === "ugc" ? "UGC" : formatLabel} avatars yet
                </div>
                <div style={{ fontSize: 11, color: C.textFaint }}>
                  Click "Regenerate Both" to generate matching avatars
                </div>
              </div>
            ) : (
              <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 12 }}>
                {(isStage ? podcastAvatars : creators?.[0]?.role === "ugc" ? ugcAvatars : podcastAvatars).map(a => (
                  <Card key={a.id} active={avatar === a.id} onClick={() => setAvatar(a.id)} style={{ padding: 0, overflow: "hidden" }}>
                    <div style={{ aspectRatio: "9/16", background: "linear-gradient(180deg, rgba(139,92,42,0.25), rgba(30,30,30,0.6))", display: "flex", alignItems: "center", justifyContent: "center", position: "relative" }}>
                      {a.url ? (
                        <img src={`${a.url}?t=${a.mtime || Date.now()}`} alt={a.id} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                      ) : (
                        <div style={{ width: 48, height: 48, borderRadius: 24, background: "rgba(255,255,255,0.05)", border: "1px solid " + C.border, display: "flex", alignItems: "center", justifyContent: "center" }}>
                          <User size={20} color="rgba(255,255,255,0.15)" />
                        </div>
                      )}
                      {avatar === a.id && <div style={{ position: "absolute", top: 6, right: 6, width: 20, height: 20, borderRadius: 10, background: C.amber, display: "flex", alignItems: "center", justifyContent: "center" }}><Check size={10} color="#000" /></div>}
                      <button onClick={(e) => { e.stopPropagation(); setRegenModal({ avatarId: a.id, role: creators?.[0]?.role || "guest", creatorIndex: 0 }); }} style={{ position: "absolute", bottom: 6, right: 6, width: 24, height: 24, borderRadius: 12, background: "rgba(0,0,0,0.7)", border: "1px solid rgba(255,255,255,0.2)", display: "flex", alignItems: "center", justifyContent: "center", cursor: "pointer", opacity: 0.7 }} title="Regenerate with notes"><RefreshCw size={12} color="#fff" /></button>
                    </div>
                    <div style={{ padding: 8 }}>
                      <div style={{ fontSize: 11, fontWeight: 600, color: C.text, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{a.id}</div>
                    </div>
                  </Card>
                ))}
              </div>
            )}
          </div>

          {/* Person 2 Avatar Selection */}
          <div>
            <div style={{ fontSize: 12, fontWeight: 700, color: isStage ? "#EC4899" : creators?.[1]?.role === "ugc" ? "#F59E0B" : "#10B981", marginBottom: 12, display: "flex", alignItems: "center", gap: 8 }}>
              <span style={{ width: 20, height: 20, borderRadius: 10, background: isStage ? "#EC4899" : creators?.[1]?.role === "ugc" ? "#F59E0B" : "#10B981", color: "#fff", display: "inline-flex", alignItems: "center", justifyContent: "center", fontSize: 10 }}>2</span>
              Select {isStage ? "Stage" : creators?.[1]?.role === "ugc" ? "UGC" : formatLabel} Avatar ({creators?.[1]?.name || "Person 2"})
              {hostAvatar && <Check size={14} color={C.green} />}
            </div>
            {(isStage ? podcastAvatars : creators?.[1]?.role === "ugc" ? ugcAvatars : podcastAvatars).length === 0 ? (
              <div style={{ padding: 24, textAlign: "center", background: "rgba(255,255,255,0.03)", borderRadius: 12, border: "1px dashed rgba(255,255,255,0.1)" }}>
                <div style={{ fontSize: 12, color: C.textDim, marginBottom: 8 }}>
                  No {isStage ? "Stage" : creators?.[1]?.role === "ugc" ? "UGC" : formatLabel} avatars yet
                </div>
                <div style={{ fontSize: 11, color: C.textFaint }}>
                  Click "Regenerate Both" to generate matching avatars
                </div>
              </div>
            ) : (
              <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 12 }}>
                {(isStage ? podcastAvatars : creators?.[1]?.role === "ugc" ? ugcAvatars : podcastAvatars).map(a => (
                  <Card key={a.id} active={hostAvatar === a.id} onClick={() => setHostAvatar(a.id)} style={{ padding: 0, overflow: "hidden" }}>
                    <div style={{ aspectRatio: "9/16", background: "linear-gradient(180deg, rgba(139,92,42,0.25), rgba(30,30,30,0.6))", display: "flex", alignItems: "center", justifyContent: "center", position: "relative" }}>
                      {a.url ? (
                        <img src={`${a.url}?t=${a.mtime || Date.now()}`} alt={a.id} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                      ) : (
                        <div style={{ width: 48, height: 48, borderRadius: 24, background: "rgba(255,255,255,0.05)", border: "1px solid " + C.border, display: "flex", alignItems: "center", justifyContent: "center" }}>
                          <User size={20} color="rgba(255,255,255,0.15)" />
                        </div>
                      )}
                      {hostAvatar === a.id && <div style={{ position: "absolute", top: 6, right: 6, width: 20, height: 20, borderRadius: 10, background: C.amber, display: "flex", alignItems: "center", justifyContent: "center" }}><Check size={10} color="#000" /></div>}
                      <button onClick={(e) => { e.stopPropagation(); setRegenModal({ avatarId: a.id, role: creators?.[1]?.role || "host", creatorIndex: 1 }); }} style={{ position: "absolute", bottom: 6, right: 6, width: 24, height: 24, borderRadius: 12, background: "rgba(0,0,0,0.7)", border: "1px solid rgba(255,255,255,0.2)", display: "flex", alignItems: "center", justifyContent: "center", cursor: "pointer", opacity: 0.7 }} title="Regenerate with notes"><RefreshCw size={12} color="#fff" /></button>
                    </div>
                    <div style={{ padding: 8 }}>
                      <div style={{ fontSize: 11, fontWeight: 600, color: C.text, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{a.id}</div>
                    </div>
                  </Card>
                ))}
              </div>
            )}
          </div>
        </div>
      ) : (
        /* Single avatar grid for solo - combine preapproved + regular avatars in animated mode */
        <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 16 }}>
          {/* Show preapproved avatars first in animated mode */}
          {isAnimated && preapprovedAvatars && preapprovedAvatars.filter(a => a.heygen_id).map(a => (
            <Card key={`preapproved-${a.id}`} active={avatar === a.id} onClick={() => setAvatar(a.id)} style={{ padding: 0, overflow: "hidden", border: avatar === a.id ? "2px solid #8B5CF6" : "2px solid rgba(139,92,246,0.5)" }}>
              <div style={{ aspectRatio: "9/16", background: "linear-gradient(180deg, rgba(139,92,246,0.3), rgba(30,30,30,0.6))", display: "flex", alignItems: "center", justifyContent: "center", position: "relative" }}>
                {a.url ? (
                  <img src={`${a.url}?t=${a.mtime || Date.now()}`} alt={a.id} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                ) : (
                  <div style={{ width: 72, height: 72, borderRadius: 36, background: "rgba(255,255,255,0.05)", border: "1px solid " + C.border, display: "flex", alignItems: "center", justifyContent: "center" }}>
                    <User size={28} color="rgba(255,255,255,0.15)" />
                  </div>
                )}
                {avatar === a.id && <div style={{ position: "absolute", top: 8, right: 8, width: 24, height: 24, borderRadius: 12, background: "#8B5CF6", display: "flex", alignItems: "center", justifyContent: "center" }}><Check size={12} color="#fff" /></div>}
                <div style={{ position: "absolute", top: 8, left: 8, padding: "4px 8px", background: "#8B5CF6", borderRadius: 6, fontSize: 9, fontWeight: 700, color: "#fff", textTransform: "uppercase" }}>HeyGen Ready</div>
              </div>
              <div style={{ padding: 12, background: "rgba(139,92,246,0.1)" }}>
                <div style={{ fontSize: 13, fontWeight: 700, color: C.text }}>{a.id.replace(/_/g, ' ')}</div>
                <div style={{ fontSize: 10, color: "#8B5CF6", marginTop: 2 }}>Pre-approved • Animated</div>
              </div>
            </Card>
          ))}
          {/* Regular avatars */}
          {filteredAvatars.map(a => (
            <Card key={a.id} active={avatar === a.id} onClick={() => setAvatar(a.id)} style={{ padding: 0, overflow: "hidden" }}>
              <div style={{ aspectRatio: "9/16", background: "linear-gradient(180deg, rgba(139,92,42,0.25), rgba(30,30,30,0.6))", display: "flex", alignItems: "center", justifyContent: "center", position: "relative" }}>
                {a.url ? (
                  <img src={`${a.url}?t=${a.mtime || Date.now()}`} alt={a.id} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                ) : (
                  <div style={{ width: 72, height: 72, borderRadius: 36, background: "rgba(255,255,255,0.05)", border: "1px solid " + C.border, display: "flex", alignItems: "center", justifyContent: "center" }}>
                    <User size={28} color="rgba(255,255,255,0.15)" />
                  </div>
                )}
                {avatar === a.id && <div style={{ position: "absolute", top: 8, right: 8, width: 24, height: 24, borderRadius: 12, background: C.amber, display: "flex", alignItems: "center", justifyContent: "center" }}><Check size={12} color="#000" /></div>}
              </div>
              <div style={{ padding: 12 }}>
                <div style={{ fontSize: 13, fontWeight: 700, color: C.text }}>{a.id}</div>
                <div style={{ fontSize: 10, color: C.textDim, marginTop: 2 }}>{a.type}</div>
              </div>
            </Card>
          ))}
          <label htmlFor="avatar-upload-input" style={{ cursor: "pointer" }}>
            <Card style={{ padding: 0, overflow: "hidden", borderStyle: "dashed" }}>
              <div style={{ aspectRatio: "9/16", display: "flex", alignItems: "center", justifyContent: "center" }}>
                {uploadingAvatar ? (
                  <Loader2 size={22} color={C.textDim} style={{ animation: "spin 1s linear infinite" }} />
                ) : (
                  <div style={{ textAlign: "center", color: C.textDim }}><Upload size={22} style={{ margin: "0 auto 8px", display: "block" }} /><div style={{ fontSize: 12 }}>Upload Image</div></div>
                )}
              </div>
              <div style={{ padding: 12 }}><div style={{ fontSize: 12, color: C.textDim }}>{uploadingAvatar ? "Uploading..." : "Custom avatar"}</div></div>
            </Card>
          </label>
        </div>
      )}

      {/* Crowd Reactions Section (Debate mode only) */}
      {isDebate && (
        <div style={{ marginTop: 32, paddingTop: 24, borderTop: "1px solid rgba(255,255,255,0.1)" }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 16 }}>
            <div>
              <div style={{ fontSize: 14, fontWeight: 700, color: C.text }}>Crowd Reactions</div>
              <div style={{ fontSize: 11, color: C.textDim }}>Audience reaction shots for cutaways</div>
            </div>
          </div>
          <div style={{ display: "flex", gap: 12, marginBottom: 16, alignItems: "center" }}>
            <input
              type="text"
              placeholder="Describe crowd member (e.g., white male 30s grey sweater)"
              value={crowdDescription}
              onChange={(e) => setCrowdDescription(e.target.value)}
              style={{
                flex: 1,
                padding: "8px 12px",
                borderRadius: 8,
                border: "1px solid " + C.border,
                background: "rgba(255,255,255,0.03)",
                color: C.text,
                fontSize: 12,
                fontFamily: "inherit",
                outline: "none",
              }}
            />
            <select
              value={crowdReaction}
              onChange={(e) => setCrowdReaction(e.target.value)}
              style={{
                padding: "8px 12px",
                borderRadius: 8,
                border: "1px solid " + C.border,
                background: "rgba(255,255,255,0.06)",
                color: C.text,
                fontSize: 12,
                fontFamily: "inherit",
                outline: "none",
                cursor: "pointer",
              }}
            >
              <option value="nodding">Nodding</option>
              <option value="thinking">Thinking</option>
              <option value="surprised">Surprised</option>
              <option value="skeptical">Skeptical</option>
            </select>
            <Btn variant="primary" size="sm" onClick={() => handleGenerateCrowd(crowdReaction)} loading={generatingCrowd} disabled={!crowdDescription.trim()}>
              Generate
            </Btn>
          </div>
          {crowdAvatars.length > 0 ? (
            <div style={{ display: "grid", gridTemplateColumns: "repeat(6, 1fr)", gap: 12 }}>
              {crowdAvatars.map(a => (
                <Card
                  key={a.id}
                  active={selectedCrowd.includes(a.id)}
                  onClick={() => {
                    if (selectedCrowd.includes(a.id)) {
                      setSelectedCrowd(selectedCrowd.filter(id => id !== a.id));
                    } else if (selectedCrowd.length < 2) {
                      setSelectedCrowd([...selectedCrowd, a.id]);
                    }
                  }}
                  style={{ padding: 0, overflow: "hidden", opacity: selectedCrowd.length >= 2 && !selectedCrowd.includes(a.id) ? 0.5 : 1 }}
                >
                  <div style={{ aspectRatio: "9/16", background: "linear-gradient(180deg, rgba(239,68,68,0.2), rgba(30,30,30,0.6))", display: "flex", alignItems: "center", justifyContent: "center", position: "relative" }}>
                    {a.url ? (
                      <img src={`${a.url}?t=${a.mtime || Date.now()}`} alt={a.id} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                    ) : (
                      <User size={20} color="rgba(255,255,255,0.15)" />
                    )}
                    {selectedCrowd.includes(a.id) && (
                      <div style={{ position: "absolute", top: 6, right: 6, width: 20, height: 20, borderRadius: 10, background: "#EF4444", display: "flex", alignItems: "center", justifyContent: "center" }}>
                        <Check size={10} color="#fff" />
                      </div>
                    )}
                  </div>
                  <div style={{ padding: 6 }}>
                    <div style={{ fontSize: 9, color: C.textDim, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                      {a.id.replace('debate_crowd_', '').replace(/_/g, ' ')}
                    </div>
                  </div>
                </Card>
              ))}
            </div>
          ) : (
            <div style={{ padding: 24, textAlign: "center", background: "rgba(255,255,255,0.03)", borderRadius: 12, border: "1px dashed rgba(255,255,255,0.1)" }}>
              <div style={{ fontSize: 12, color: C.textDim }}>No crowd reactions yet</div>
              <div style={{ fontSize: 11, color: C.textFaint, marginTop: 4 }}>Click a button above to generate</div>
            </div>
          )}
          {selectedCrowd.length > 0 && (
            <div style={{ marginTop: 12, fontSize: 11, color: C.textDim }}>
              Selected {selectedCrowd.length}/2 crowd reactions for cutaways
            </div>
          )}
        </div>
      )}

      {/* Regenerate Modal */}
      {regenModal && (
        <div style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.8)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 1000 }} onClick={() => setRegenModal(null)}>
          <div style={{ background: C.surface, borderRadius: 12, padding: 24, width: 400, maxWidth: "90vw" }} onClick={(e) => e.stopPropagation()}>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 16 }}>
              <h3 style={{ margin: 0, fontSize: 16, color: C.text }}>Regenerate Avatar</h3>
              <button onClick={() => setRegenModal(null)} style={{ background: "none", border: "none", cursor: "pointer", padding: 4 }}><X size={18} color={C.textDim} /></button>
            </div>
            <p style={{ fontSize: 13, color: C.textDim, marginBottom: 16 }}>
              Regenerating for: <strong style={{ color: C.amber }}>{regenModal.role === "guest" ? creators?.[0]?.name || "Person 1" : creators?.[1]?.name || "Person 2"}</strong>
            </p>
            <div style={{ marginBottom: 16 }}>
              <label style={{ fontSize: 12, color: C.textDim, display: "block", marginBottom: 6 }}>Notes (what to change)</label>
              <textarea
                value={regenNotes}
                onChange={(e) => setRegenNotes(e.target.value)}
                placeholder="e.g. Make hair shorter, add glasses, more serious expression, lighter skin tone..."
                style={{ width: "100%", minHeight: 80, padding: 12, borderRadius: 8, border: "1px solid " + C.border, background: C.bg, color: C.text, fontSize: 13, resize: "vertical" }}
              />
            </div>
            <div style={{ display: "flex", gap: 12, justifyContent: "flex-end" }}>
              <Btn variant="secondary" onClick={() => setRegenModal(null)} disabled={regenerating}>Cancel</Btn>
              <Btn onClick={handleRegenerate} loading={regenerating} icon={<RefreshCw size={14} />}>
                {regenerating ? "Regenerating..." : "Regenerate"}
              </Btn>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function S4({ expandedClips, clips, loadingClips, onGenerateClips, onRefreshAll, generatingClips, onGenerateScene, generatingScenes, onExportPrompts, onPreviewClip, creators, avatars, selectedAvatar, selectedHostAvatar, scriptId }) {
  // Count how many are splits vs originals
  const splitCount = expandedClips.filter(c => c.is_split).length;
  const subtitle = splitCount > 0
    ? `Long dialogues auto-split into ${expandedClips.length} shorter clips for cleaner generation`
    : `Generate ${expandedClips.length} clips via Veo API`;

  // Helper to check if scene is UGC based on style or speaker matching UGC creator
  const isSceneUgc = (scene) => {
    if (scene.style === "ugc" || scene.scene_type === "hook") return true;
    const speaker = (scene.speaker || "").toLowerCase();
    return creators?.some(c =>
      c.role === "ugc" && (
        c.name?.toLowerCase() === speaker ||
        c.id?.toLowerCase() === speaker ||
        (speaker.includes("person 2") && creators.indexOf(c) === 1) ||
        (speaker.includes("person 1") && creators.indexOf(c) === 0)
      )
    );
  };

  // Helper to get avatar URL for a scene
  const getSceneAvatarUrl = (scene) => {
    const isUgc = isSceneUgc(scene);
    const ugcCreatorIndex = creators?.findIndex(c => c.role === "ugc") ?? -1;
    const podcastCreatorIndex = creators?.findIndex(c => c.role === "podcast" || c.role === "host" || c.role === "guest") ?? -1;

    let avatarId;
    if (isUgc) {
      avatarId = ugcCreatorIndex === 0 ? selectedAvatar : (ugcCreatorIndex === 1 ? selectedHostAvatar : selectedAvatar);
    } else {
      avatarId = podcastCreatorIndex === 0 ? selectedAvatar : (podcastCreatorIndex === 1 ? selectedHostAvatar : selectedAvatar);
    }

    const avatarObj = avatars?.find(a => a.id === avatarId);
    return avatarObj?.url;
  };

  return (
    <div>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 24 }}>
        <div><Label>Video Generation</Label><p style={{ fontSize: 12, color: C.textFaint, margin: "-8px 0 0" }}>{subtitle}</p></div>
        <div style={{ display: "flex", gap: 8 }}>
          <Btn size="sm" variant="secondary" icon={<Eye size={12} />} onClick={() => onGenerateClips(false, 3)} loading={generatingClips} title="Generate first 3 clips to test">
            Test 3
          </Btn>
          <Btn size="sm" icon={<Zap size={12} />} onClick={() => onGenerateClips()} loading={generatingClips}>
            {generatingClips ? "Generating..." : "Generate All"}
          </Btn>
          <Btn variant="secondary" size="sm" icon={<RefreshCw size={12} />} onClick={onRefreshAll} disabled={generatingClips}>
            Refresh All
          </Btn>
          <Btn variant="ghost" size="sm" icon={<Download size={12} />} onClick={onExportPrompts}>Export Prompts</Btn>
          <Btn variant="secondary" size="sm" icon={<Download size={12} />} onClick={() => window.location.href = `/api/clips/download${scriptId ? `?script_id=${scriptId}` : ''}`}>Download All</Btn>
        </div>
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
        {expandedClips.map(sc => {
          const clipId = sc.clip_id || `scene_${String(sc.scene_number).padStart(2, '0')}`;
          const clip = clips.find(c => c.name === `${clipId}.mp4`);
          const isGenerating = generatingScenes?.includes(clipId) || generatingScenes?.includes(sc.scene_number);
          const status = clip ? "ready" : isGenerating ? "generating" : "pending";
          const st = { ready: { bg: "rgba(16,185,129,0.06)", border: C.greenBorder, color: C.green, label: "Ready" }, generating: { bg: "rgba(245,158,11,0.06)", border: "rgba(245,158,11,0.25)", color: C.amber, label: "Generating..." }, pending: { bg: C.card, border: C.border, color: C.textDim, label: "Pending" } }[status];

          // Display name: "Scene 1" or "Scene 1a" for splits
          const displayName = sc.is_split
            ? `Scene ${sc.scene_number}${clipId.slice(-1)}`
            : `Scene ${sc.scene_number}`;

          // Determine if UGC or Podcast style (check style, scene_type, or speaker matching)
          const isUgcScene = isSceneUgc(sc);

          const avatarUrl = getSceneAvatarUrl(sc);

          return (
            <div key={clipId} style={{ borderRadius: 14, border: "1px solid " + st.border, background: st.bg, padding: 16, display: "flex", alignItems: "center", gap: 16 }}>
              <div style={{ width: 56, height: 96, borderRadius: 10, background: "rgba(0,0,0,0.4)", border: "1px solid " + C.border, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0, position: "relative", overflow: "hidden" }}>
                {/* Avatar thumbnail */}
                {avatarUrl ? (
                  <img src={avatarUrl} alt="Avatar" style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                ) : status === "ready" ? (
                  <Play size={14} color="rgba(255,255,255,0.5)" />
                ) : status === "generating" ? (
                  <div style={{ width: 18, height: 18, borderRadius: 9, border: "2px solid " + C.amber, borderTopColor: "transparent", animation: "spin 1s linear infinite" }} />
                ) : (
                  <Video size={14} color="rgba(255,255,255,0.1)" />
                )}
                {/* Style indicator */}
                <div style={{ position: "absolute", top: 4, left: 4, right: 4, padding: "2px 4px", background: isUgcScene ? "#F59E0B" : "#10B981", borderRadius: 4, fontSize: 8, fontWeight: 700, color: "#000", textAlign: "center", textTransform: "uppercase" }}>
                  {isUgcScene ? "UGC" : "Podcast"}
                </div>
              </div>
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 4 }}>
                  <span style={{ fontSize: 12, fontWeight: 700, color: C.textMuted }}>{displayName}</span>
                  <span style={{ fontSize: 10, fontWeight: 600, color: st.color }}>{st.label}</span>
                  <Badge color="dim">{sc.duration_seconds}s</Badge>
                  {sc.is_split && <Badge color="blue">split {sc.split_index + 1}/{sc.split_total}</Badge>}
                  <span style={{ fontSize: 9, fontWeight: 600, padding: "2px 6px", borderRadius: 4, background: isUgcScene ? "rgba(245,158,11,0.2)" : "rgba(16,185,129,0.2)", color: isUgcScene ? "#F59E0B" : "#10B981" }}>
                    {isUgcScene ? "UGC" : "Podcast"}
                  </span>
                </div>
                <p style={{ fontSize: 12, color: C.textDim, margin: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>"{sc.dialogue}"</p>
                <div style={{ fontSize: 10, color: C.textFaint, marginTop: 6 }}>{sc.speaker} - {sc.emotion}</div>
              </div>
              <div style={{ display: "flex", gap: 6 }}>
                {status === "ready" && !isGenerating && (
                  <>
                    <Btn variant="secondary" size="sm" icon={<Eye size={12} />} onClick={() => onPreviewClip(clip)}>View</Btn>
                    <Btn variant="secondary" size="sm" icon={<RefreshCw size={12} />} onClick={() => { console.log("Regen clip:", clipId); onGenerateScene(clipId); }}>Redo</Btn>
                  </>
                )}
                {status === "ready" && isGenerating && (
                  <Btn variant="secondary" size="sm" icon={<Loader2 size={12} style={{ animation: "spin 1s linear infinite" }} />} disabled>Regenerating...</Btn>
                )}
                {status === "pending" && <Btn variant="secondary" size="sm" icon={<Zap size={10} />} onClick={() => onGenerateScene(clipId)}>Generate</Btn>}
                {status === "generating" && <Btn variant="secondary" size="sm" icon={<Loader2 size={10} style={{ animation: "spin 1s linear infinite" }} />} disabled>Generating...</Btn>}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function ClipTrimCard({ clip, clipUrl, trimPoints, onTrimChange }) {
  const videoRef = useRef(null);
  const [duration, setDuration] = useState(clip.duration || 6);
  const [playing, setPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [showCutSliders, setShowCutSliders] = useState(false);

  const inPoint = trimPoints?.in ?? 0;
  const outPoint = trimPoints?.out ?? duration;
  const cuts = trimPoints?.cuts ?? [];
  const speed = trimPoints?.speed ?? 1.0;

  // Apply playback speed to video preview
  useEffect(() => {
    if (videoRef.current) {
      videoRef.current.playbackRate = speed;
    }
  }, [speed]);

  // Get the first cut (we support one cut per clip for simplicity)
  const cut = cuts[0] || null;

  const handleLoadedMetadata = () => {
    if (videoRef.current) {
      setDuration(videoRef.current.duration);
      if (!trimPoints?.out) {
        onTrimChange({ in: 0, out: videoRef.current.duration, cuts: [], speed: 1.0 });
      }
    }
  };

  const handleTimeUpdate = () => {
    if (videoRef.current) {
      const time = videoRef.current.currentTime;
      setCurrentTime(time);

      // Skip over cut section during playback
      if (cut && time >= cut.start && time < cut.end) {
        videoRef.current.currentTime = cut.end;
        return;
      }

      // Stop at out point
      if (time >= outPoint) {
        videoRef.current.pause();
        setPlaying(false);
      }
    }
  };

  const togglePlay = () => {
    if (videoRef.current) {
      if (playing) {
        videoRef.current.pause();
      } else {
        videoRef.current.currentTime = inPoint;
        videoRef.current.play();
      }
      setPlaying(!playing);
    }
  };

  const formatTime = (t) => `${Math.floor(t)}.${Math.floor((t % 1) * 10)}s`;

  // Calculate used duration (total minus cut)
  const cutDuration = cut ? (cut.end - cut.start) : 0;
  const usedDuration = (outPoint - inPoint) - cutDuration;

  const handleAddCut = () => {
    // Add a default cut in the middle of the clip
    const mid = (inPoint + outPoint) / 2;
    onTrimChange({ in: inPoint, out: outPoint, cuts: [{ start: mid - 0.5, end: mid + 0.5 }], speed });
    setShowCutSliders(true);
  };

  const handleRemoveCut = () => {
    onTrimChange({ in: inPoint, out: outPoint, cuts: [], speed });
    setShowCutSliders(false);
  };

  const handleCutStartChange = (val) => {
    const newStart = Math.min(parseFloat(val), (cut?.end || outPoint) - 0.2);
    onTrimChange({ in: inPoint, out: outPoint, cuts: [{ start: newStart, end: cut?.end || newStart + 1 }], speed });
  };

  const handleCutEndChange = (val) => {
    const newEnd = Math.max(parseFloat(val), (cut?.start || inPoint) + 0.2);
    onTrimChange({ in: inPoint, out: outPoint, cuts: [{ start: cut?.start || newEnd - 1, end: newEnd }], speed });
  };

  return (
    <div style={{ borderRadius: 12, border: "1px solid " + C.border, background: C.card, padding: 12, display: "flex", gap: 12 }}>
      {/* Mini video preview */}
      <div style={{ position: "relative", width: 100, height: 140, borderRadius: 8, overflow: "hidden", flexShrink: 0, background: "#000" }}>
        <video
          ref={videoRef}
          src={clipUrl}
          onLoadedMetadata={handleLoadedMetadata}
          onTimeUpdate={handleTimeUpdate}
          onEnded={() => setPlaying(false)}
          style={{ width: "100%", height: "100%", objectFit: "cover" }}
        />
        <div style={{
          position: "absolute", top: 4, left: 0, right: 0,
          textAlign: "center", fontSize: 12, fontWeight: 700,
          color: "#fff", textShadow: "0 1px 3px rgba(0,0,0,0.8)", fontFamily: "monospace"
        }}>
          {currentTime.toFixed(1)}s
        </div>
        <button
          onClick={togglePlay}
          style={{
            position: "absolute", top: "40%", left: "50%", transform: "translate(-50%, -50%)",
            width: 28, height: 28, borderRadius: 14, background: "rgba(0,0,0,0.6)", border: "none",
            display: "flex", alignItems: "center", justifyContent: "center", cursor: "pointer"
          }}
        >
          {playing ? <span style={{ color: "#fff", fontSize: 10 }}>⏸</span> : <Play size={12} color="#fff" />}
        </button>
        {!playing && currentTime > 0 && (
          <div style={{ position: "absolute", bottom: 4, left: 4, right: 4, display: "flex", flexDirection: "column", gap: 3 }}>
            <div style={{ display: "flex", gap: 4 }}>
              <button
                onClick={() => onTrimChange({ in: currentTime, out: outPoint, cuts, speed })}
                style={{ flex: 1, padding: "3px 0", fontSize: 8, fontWeight: 700, background: C.amber, color: "#000", border: "none", borderRadius: 4, cursor: "pointer" }}
              >SET IN</button>
              <button
                onClick={() => onTrimChange({ in: inPoint, out: currentTime, cuts, speed })}
                style={{ flex: 1, padding: "3px 0", fontSize: 8, fontWeight: 700, background: C.green, color: "#000", border: "none", borderRadius: 4, cursor: "pointer" }}
              >SET OUT</button>
            </div>
            {(cut || showCutSliders) && (
              <div style={{ display: "flex", gap: 4 }}>
                <button
                  onClick={() => onTrimChange({ in: inPoint, out: outPoint, cuts: [{ start: currentTime, end: cut?.end || Math.min(currentTime + 1, outPoint) }], speed })}
                  style={{ flex: 1, padding: "3px 0", fontSize: 8, fontWeight: 700, background: "#f87171", color: "#fff", border: "none", borderRadius: 4, cursor: "pointer" }}
                >✂️ FROM</button>
                <button
                  onClick={() => onTrimChange({ in: inPoint, out: outPoint, cuts: [{ start: cut?.start || Math.max(currentTime - 1, inPoint), end: currentTime }], speed })}
                  style={{ flex: 1, padding: "3px 0", fontSize: 8, fontWeight: 700, background: "#dc2626", color: "#fff", border: "none", borderRadius: 4, cursor: "pointer" }}
                >✂️ TO</button>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Trim controls */}
      <div style={{ flex: 1, display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 4 }}>
            <span style={{ fontSize: 11, fontWeight: 700, color: C.textMuted }}>{clip.name?.replace('.mp4', '') || clip.clip_id}</span>
            <Badge color={usedDuration < duration || speed !== 1.0 ? "amber" : "dim"}>{formatTime(usedDuration / speed)}</Badge>
            {speed !== 1.0 && <Badge color="purple">{speed.toFixed(2)}x</Badge>}
            {cut && <Badge color="red">cut: {formatTime(cutDuration)}</Badge>}
          </div>
          <p style={{ fontSize: 10, color: C.textDim, margin: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
            {clip.dialogue || "Clip " + clip.name}
          </p>
        </div>

        {/* Sliders */}
        <div style={{ marginTop: 8 }}>
          {/* IN slider */}
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
            <span style={{ fontSize: 9, color: C.amber, width: 28 }}>IN</span>
            <input type="range" min={0} max={duration} step={0.1} value={inPoint}
              onChange={(e) => onTrimChange({ in: Math.min(parseFloat(e.target.value), outPoint - 0.5), out: outPoint, cuts, speed })}
              style={{ flex: 1, height: 4, accentColor: C.amber }} />
            <span style={{ fontSize: 9, color: C.textMuted, width: 28, textAlign: "right" }}>{formatTime(inPoint)}</span>
          </div>
          {/* OUT slider */}
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
            <span style={{ fontSize: 9, color: C.green, width: 28 }}>OUT</span>
            <input type="range" min={0} max={duration} step={0.1} value={outPoint}
              onChange={(e) => onTrimChange({ in: inPoint, out: Math.max(parseFloat(e.target.value), inPoint + 0.5), cuts, speed })}
              style={{ flex: 1, height: 4, accentColor: C.green }} />
            <span style={{ fontSize: 9, color: C.textMuted, width: 28, textAlign: "right" }}>{formatTime(outPoint)}</span>
          </div>
          {/* SPEED slider */}
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
            <span style={{ fontSize: 9, color: "#a78bfa", width: 28 }}>⚡</span>
            <input type="range" min={0.8} max={1.5} step={0.05} value={speed}
              onChange={(e) => onTrimChange({ in: inPoint, out: outPoint, cuts, speed: parseFloat(e.target.value) })}
              style={{ flex: 1, height: 4, accentColor: "#a78bfa" }} />
            <span style={{ fontSize: 9, color: speed !== 1.0 ? "#a78bfa" : C.textMuted, fontWeight: speed !== 1.0 ? 700 : 400, width: 32, textAlign: "right" }}>{speed.toFixed(2)}x</span>
          </div>
          {/* CUT sliders - show if cut exists or user clicked add */}
          {(cut || showCutSliders) ? (
            <>
              <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 4 }}>
                <span style={{ fontSize: 9, color: "#f87171", width: 28 }}>✂️ from</span>
                <input type="range" min={inPoint} max={outPoint} step={0.1} value={cut?.start || inPoint}
                  onChange={(e) => handleCutStartChange(e.target.value)}
                  style={{ flex: 1, height: 4, accentColor: "#f87171" }} />
                <span style={{ fontSize: 9, color: C.textMuted, width: 28, textAlign: "right" }}>{formatTime(cut?.start || 0)}</span>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <span style={{ fontSize: 9, color: "#f87171", width: 28 }}>✂️ to</span>
                <input type="range" min={inPoint} max={outPoint} step={0.1} value={cut?.end || outPoint}
                  onChange={(e) => handleCutEndChange(e.target.value)}
                  style={{ flex: 1, height: 4, accentColor: "#f87171" }} />
                <span style={{ fontSize: 9, color: C.textMuted, width: 28, textAlign: "right" }}>{formatTime(cut?.end || 0)}</span>
                <button onClick={handleRemoveCut} style={{ fontSize: 9, color: "#f87171", background: "none", border: "none", cursor: "pointer", padding: 0 }}>✕</button>
              </div>
            </>
          ) : (
            <button
              onClick={handleAddCut}
              style={{ fontSize: 9, color: C.textDim, background: "rgba(248,113,113,0.1)", border: "1px solid rgba(248,113,113,0.2)", borderRadius: 4, padding: "4px 8px", cursor: "pointer", marginTop: 4 }}
            >
              ✂️ Add cut (remove middle section)
            </button>
          )}
        </div>
      </div>
    </div>
  );
}


function VideoTrimmer({ videoUrl, videoName, onTrimComplete }) {
  const videoRef = useRef(null);
  const timelineRef = useRef(null);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [trimming, setTrimming] = useState(false);
  const [thumbnails, setThumbnails] = useState([]);
  const [splits, setSplits] = useState([]); // Split points (times)
  const [selectedClip, setSelectedClip] = useState(null); // Selected clip index
  const [history, setHistory] = useState([]); // For undo
  const [isDragging, setIsDragging] = useState(false);
  const [dragStart, setDragStart] = useState(null);
  const [dragEnd, setDragEnd] = useState(null);
  const [isDraggingPlayhead, setIsDraggingPlayhead] = useState(false);
  const [isSelecting, setIsSelecting] = useState(false);

  // Generate thumbnails
  useEffect(() => {
    if (!duration || !videoRef.current) return;
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');
    canvas.width = 60;
    canvas.height = 40;
    const thumbs = [];
    const numThumbs = Math.min(30, Math.ceil(duration / 2));
    let loaded = 0;
    for (let i = 0; i < numThumbs; i++) {
      const tempVideo = document.createElement('video');
      tempVideo.src = videoUrl;
      tempVideo.muted = true;
      const time = (i / numThumbs) * duration;
      tempVideo.onloadeddata = () => { tempVideo.currentTime = time; };
      tempVideo.onseeked = () => {
        ctx.drawImage(tempVideo, 0, 0, canvas.width, canvas.height);
        thumbs[i] = canvas.toDataURL('image/jpeg', 0.5);
        loaded++;
        if (loaded === numThumbs) setThumbnails([...thumbs]);
      };
    }
  }, [duration, videoUrl]);

  // Get clips from splits
  const getClips = () => {
    if (!duration) return [];
    const points = [0, ...splits.filter(s => s > 0 && s < duration).sort((a, b) => a - b), duration];
    return points.slice(0, -1).map((start, i) => ({
      start,
      end: points[i + 1],
      duration: points[i + 1] - start,
      deleted: false,
      index: i
    }));
  };

  const [deletedRanges, setDeletedRanges] = useState([]); // Array of [start, end] ranges

  const handleSplit = () => {
    if (currentTime > 0.5 && currentTime < duration - 0.5) {
      const exists = splits.some(s => Math.abs(s - currentTime) < 0.3);
      if (!exists) {
        setHistory([...history, { splits: [...splits], deleted: [...deletedRanges] }]);
        setSplits([...splits, currentTime]);
      }
    }
  };

  const handleDelete = () => {
    if (selectedClip !== null) {
      const clips = getClips();
      const clip = clips[selectedClip];
      if (clip) {
        setHistory([...history, { splits: [...splits], deleted: [...deletedRanges] }]);
        setDeletedRanges([...deletedRanges, [clip.start, clip.end]]);
        setSelectedClip(null);
      }
    }
  };

  const handleUndo = () => {
    if (history.length > 0) {
      const last = history[history.length - 1];
      setSplits(last.splits);
      setDeletedRanges(last.deleted);
      setHistory(history.slice(0, -1));
    }
  };

  const isClipDeleted = (clip) => {
    return deletedRanges.some(([s, e]) => Math.abs(clip.start - s) < 0.3 && Math.abs(clip.end - e) < 0.3);
  };

  const getTimeFromX = (e) => {
    if (!timelineRef.current) return 0;
    const rect = timelineRef.current.getBoundingClientRect();
    const x = e.clientX - rect.left;
    return Math.max(0, Math.min(duration, (x / rect.width) * duration));
  };

  // Click on timeline = seek
  const handleTimelineClick = (e) => {
    if (!isDragging && !isSelecting && !isDraggingPlayhead) {
      const time = getTimeFromX(e);
      if (videoRef.current) {
        videoRef.current.currentTime = time;
      }
    }
  };

  // Drag playhead to scrub
  const handlePlayheadMouseDown = (e) => {
    e.stopPropagation();
    setIsDraggingPlayhead(true);
  };

  // Shift+drag or right-click drag = select range to cut
  const handleMouseDown = (e) => {
    if (e.shiftKey || e.button === 2) {
      e.preventDefault();
      const time = getTimeFromX(e);
      setIsSelecting(true);
      setDragStart(time);
      setDragEnd(time);
    }
  };

  const handleMouseMove = (e) => {
    const time = getTimeFromX(e);

    if (isDraggingPlayhead && videoRef.current) {
      videoRef.current.currentTime = time;
    }

    if (isSelecting) {
      setDragEnd(time);
    }
  };

  const handleMouseUp = () => {
    if (isDraggingPlayhead) {
      setIsDraggingPlayhead(false);
    }

    if (isSelecting && dragStart !== null && dragEnd !== null) {
      const start = Math.min(dragStart, dragEnd);
      const end = Math.max(dragStart, dragEnd);

      if (end - start > 0.3) {
        // Save history for undo
        setHistory([...history, { splits: [...splits], deleted: [...deletedRanges] }]);

        // Add splits at both ends (if not at very start/end)
        const newSplits = [...splits];
        if (start > 0.3) newSplits.push(start);
        if (end < duration - 0.3) newSplits.push(end);

        // Sort and dedupe
        const sortedSplits = [...new Set(newSplits)].sort((a, b) => a - b);
        setSplits(sortedSplits);

        // Calculate the actual clip boundaries after splits
        const actualStart = start <= 0.3 ? 0 : start;
        const actualEnd = end >= duration - 0.3 ? duration : end;

        // Mark this range as deleted
        setDeletedRanges([...deletedRanges, [actualStart, actualEnd]]);
      }
    }

    setIsSelecting(false);
    setDragStart(null);
    setDragEnd(null);
  };

  const handleExport = async () => {
    if (!deletedRanges.length) return;
    setTrimming(true);
    try {
      const result = await api.trimVideo({ videoPath: videoName, cuts: deletedRanges });
      onTrimComplete?.(result);
    } catch (e) {
      alert("Failed: " + e.message);
    }
    setTrimming(false);
  };

  const formatTimecode = (t) => {
    const m = Math.floor(t / 60);
    const s = Math.floor(t % 60);
    const f = Math.floor((t % 1) * 30);
    return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}:${f.toString().padStart(2, '0')}`;
  };

  const clips = getClips();
  const activeClips = clips.filter(c => !isClipDeleted(c));

  return (
    <div style={{ marginTop: 32, background: "#1a1a1a", borderRadius: 12, overflow: "hidden" }}>
      {/* Video preview */}
      <div style={{ display: "flex", justifyContent: "center", padding: 24, background: "#111" }}>
        <video
          ref={videoRef}
          src={videoUrl}
          onTimeUpdate={() => setCurrentTime(videoRef.current?.currentTime || 0)}
          onLoadedMetadata={() => setDuration(videoRef.current?.duration || 0)}
          style={{ maxHeight: 300, borderRadius: 8, background: "#000" }}
        />
      </div>

      {/* Controls bar */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "12px 20px", background: "#222", borderBottom: "1px solid #333" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          {/* Undo */}
          <button onClick={handleUndo} disabled={history.length === 0} style={{ display: "flex", alignItems: "center", gap: 4, padding: "8px 12px", background: history.length > 0 ? "rgba(255,255,255,0.1)" : "transparent", border: "none", borderRadius: 6, color: history.length > 0 ? "#fff" : "#555", fontSize: 12, cursor: history.length > 0 ? "pointer" : "default", fontFamily: "inherit" }}>
            <RefreshCw size={14} /> Undo
          </button>
          {/* Split */}
          <button onClick={handleSplit} style={{ display: "flex", alignItems: "center", gap: 4, padding: "8px 12px", background: "rgba(255,255,255,0.1)", border: "none", borderRadius: 6, color: "#fff", fontSize: 12, cursor: "pointer", fontFamily: "inherit" }}>
            <Scissors size={14} /> Split
          </button>
          <span style={{ fontSize: 11, color: "#666", marginLeft: 8 }}>Shift+drag to select & cut</span>
          {/* Delete */}
          <button onClick={handleDelete} disabled={selectedClip === null || (selectedClip !== null && isClipDeleted(clips[selectedClip]))} style={{ display: "flex", alignItems: "center", gap: 4, padding: "8px 12px", background: selectedClip !== null && !isClipDeleted(clips[selectedClip]) ? "rgba(239,68,68,0.2)" : "transparent", border: "none", borderRadius: 6, color: selectedClip !== null && !isClipDeleted(clips[selectedClip]) ? "#f87171" : "#555", fontSize: 12, cursor: selectedClip !== null && !isClipDeleted(clips[selectedClip]) ? "pointer" : "default", fontFamily: "inherit" }}>
            <X size={14} /> Delete
          </button>
        </div>

        {/* Playback */}
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <button onClick={() => videoRef.current && (videoRef.current.currentTime -= 5)} style={{ background: "none", border: "none", color: "#888", cursor: "pointer" }}>
            <ChevronLeft size={20} />
          </button>
          <button onClick={() => videoRef.current?.paused ? videoRef.current.play() : videoRef.current?.pause()} style={{ background: "rgba(255,255,255,0.1)", border: "none", color: "#fff", cursor: "pointer", width: 36, height: 36, borderRadius: 18, display: "flex", alignItems: "center", justifyContent: "center" }}>
            <Play size={16} style={{ marginLeft: 1 }} />
          </button>
          <button onClick={() => videoRef.current && (videoRef.current.currentTime += 5)} style={{ background: "none", border: "none", color: "#888", cursor: "pointer" }}>
            <ChevronRight size={20} />
          </button>
          <span style={{ color: "#fff", fontFamily: "monospace", fontSize: 13 }}>{formatTimecode(currentTime)}</span>
        </div>

        {/* Export */}
        {deletedRanges.length > 0 && (
          <button onClick={handleExport} disabled={trimming} style={{ padding: "8px 20px", background: "#2dd4bf", border: "none", borderRadius: 6, color: "#000", fontSize: 12, fontWeight: 600, cursor: "pointer", fontFamily: "inherit" }}>
            {trimming ? "Exporting..." : "Export"}
          </button>
        )}
        {deletedRanges.length === 0 && <div style={{ width: 80 }} />}
      </div>

      {/* Timeline */}
      <div style={{ padding: "20px", background: "#1a1a1a", position: "relative" }}>
        {/* Time ruler */}
        <div style={{ display: "flex", marginBottom: 4, marginLeft: 60 }}>
          {[0, 0.25, 0.5, 0.75, 1].map((p) => (
            <div key={p} style={{ flex: 1, fontSize: 10, color: "#666" }}>
              {formatTimecode(duration * p).slice(0, 5)}
            </div>
          ))}
        </div>

        {/* Track container */}
        <div style={{ display: "flex" }}>
          {/* Track label */}
          <div style={{ width: 50, paddingTop: 8, textAlign: "center" }}>
            <div style={{ width: 40, height: 40, margin: "0 auto", background: "#333", borderRadius: 6, display: "flex", alignItems: "center", justifyContent: "center", border: "1px dashed #555" }}>
              <Video size={16} color="#666" />
            </div>
          </div>

          {/* Timeline track */}
          <div
            ref={timelineRef}
            onClick={handleTimelineClick}
            onMouseDown={handleMouseDown}
            onMouseMove={handleMouseMove}
            onMouseUp={handleMouseUp}
            onMouseLeave={handleMouseUp}
            onContextMenu={(e) => e.preventDefault()}
            style={{ flex: 1, position: "relative", height: 80, cursor: "pointer", userSelect: "none" }}
          >
            {/* Clips */}
            <div style={{ display: "flex", height: "100%", gap: 2 }}>
              {clips.map((clip) => {
                const isDeleted = isClipDeleted(clip);
                const isSelected = selectedClip === clip.index;
                const clipThumbs = thumbnails.slice(
                  Math.floor((clip.start / duration) * thumbnails.length),
                  Math.ceil((clip.end / duration) * thumbnails.length)
                );

                return (
                  <div
                    key={clip.index}
                    onClick={(e) => { e.stopPropagation(); if (!isDeleted) setSelectedClip(isSelected ? null : clip.index); }}
                    style={{
                      flex: clip.duration,
                      background: isDeleted ? "#2a2a2a" : "#1e3a3a",
                      borderRadius: 4,
                      overflow: "hidden",
                      opacity: isDeleted ? 0.3 : 1,
                      border: isSelected ? "2px solid #fff" : "2px solid transparent",
                      cursor: isDeleted ? "default" : "pointer",
                      display: "flex",
                      flexDirection: "column",
                    }}
                  >
                    {/* Clip header */}
                    <div style={{ padding: "2px 6px", background: isDeleted ? "#333" : "#2dd4bf", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                      <span style={{ fontSize: 9, color: isDeleted ? "#666" : "#000", fontWeight: 500, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{videoName}</span>
                      <span style={{ fontSize: 9, color: isDeleted ? "#666" : "#000" }}>{formatTimecode(clip.duration).slice(0, 5)}</span>
                    </div>
                    {/* Thumbnails */}
                    <div style={{ flex: 1, display: "flex", overflow: "hidden" }}>
                      {clipThumbs.length > 0 ? clipThumbs.map((thumb, i) => (
                        <div key={i} style={{ flex: 1, backgroundImage: `url(${thumb})`, backgroundSize: "cover", backgroundPosition: "center" }} />
                      )) : (
                        <div style={{ flex: 1, background: isDeleted ? "#222" : "#1a2f2f" }} />
                      )}
                    </div>
                    {/* Waveform (fake) */}
                    <div style={{ height: 16, background: isDeleted ? "#222" : "#1a2f2f", display: "flex", alignItems: "flex-end", padding: "0 2px", gap: 1 }}>
                      {Array.from({ length: 30 }).map((_, i) => (
                        <div key={i} style={{ flex: 1, height: `${20 + Math.random() * 60}%`, background: isDeleted ? "#333" : "#2dd4bf", borderRadius: 1, opacity: 0.6 }} />
                      ))}
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Drag selection overlay */}
            {isSelecting && dragStart !== null && dragEnd !== null && (
              <div style={{
                position: "absolute",
                left: `${(Math.min(dragStart, dragEnd) / duration) * 100}%`,
                width: `${(Math.abs(dragEnd - dragStart) / duration) * 100}%`,
                top: 0,
                height: "100%",
                background: "rgba(239, 68, 68, 0.4)",
                border: "2px solid #ef4444",
                borderRadius: 4,
                zIndex: 25,
                pointerEvents: "none",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
              }}>
                <span style={{ background: "#ef4444", color: "#fff", padding: "2px 8px", borderRadius: 4, fontSize: 11, fontWeight: 600 }}>
                  {Math.abs(dragEnd - dragStart).toFixed(1)}s
                </span>
              </div>
            )}

            {/* Playhead - draggable */}
            <div
              onMouseDown={handlePlayheadMouseDown}
              style={{
                position: "absolute",
                left: `${(currentTime / duration) * 100}%`,
                top: -10,
                height: "calc(100% + 20px)",
                width: 16,
                marginLeft: -7,
                zIndex: 30,
                cursor: "ew-resize",
                display: "flex",
                justifyContent: "center",
              }}
            >
              <div style={{
                width: 2,
                height: "100%",
                background: "#f59e0b",
                boxShadow: "0 0 4px rgba(245,158,11,0.5)",
              }} />
              <div style={{
                position: "absolute",
                top: 0,
                left: "50%",
                transform: "translateX(-50%)",
                width: 14,
                height: 14,
                background: "#f59e0b",
                borderRadius: 3,
                cursor: "ew-resize",
              }} />
            </div>

            {/* Split markers */}
            {splits.map((split, i) => (
              <div key={i} style={{
                position: "absolute",
                left: `${(split / duration) * 100}%`,
                top: "50%",
                transform: "translate(-50%, -50%)",
                width: 10,
                height: 10,
                background: "#fff",
                borderRadius: "50%",
                border: "2px solid #333",
                zIndex: 15,
                pointerEvents: "none",
              }} />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

// Caption style presets (like VEED)
const CAPTION_PRESETS = [
  { id: "viral", name: "Viral", preview: "word WORD", colors: { main: "#FFFFFF", highlight: "#FFFF00" }, font: "bold" },
  { id: "clean", name: "Clean", preview: "word word", colors: { main: "#FFFFFF", highlight: "#FFFFFF" }, font: "bold" },
  { id: "neon", name: "Neon", preview: "word WORD", colors: { main: "#00FF00", highlight: "#FF00FF" }, font: "bold" },
  { id: "fire", name: "Fire", preview: "word WORD", colors: { main: "#FFFFFF", highlight: "#FF6B00" }, font: "bold" },
  { id: "ice", name: "Ice", preview: "word WORD", colors: { main: "#FFFFFF", highlight: "#00BFFF" }, font: "bold" },
  { id: "minimal", name: "Minimal", preview: "word word", colors: { main: "#FFFFFF", highlight: "#FFFFFF" }, font: "normal" },
];

function CaptionsEditor({ videoUrl, videoName, onCaptionComplete, scenes = [] }) {
  const [captions, setCaptions] = useState([]);
  const [transcribing, setTranscribing] = useState(false);
  const [burning, setBurning] = useState(false);
  const [selectedPreset, setSelectedPreset] = useState("viral");
  const [editingIndex, setEditingIndex] = useState(null);
  const [currentTime, setCurrentTime] = useState(0);
  const [timingOffset, setTimingOffset] = useState(0); // Seconds to shift captions
  const [captionPosition, setCaptionPosition] = useState(350); // Pixels from bottom (0-800)
  const [captionScale, setCaptionScale] = useState(100); // Font scale percentage
  const [isDraggingCaption, setIsDraggingCaption] = useState(false);
  const [cleanAudioEnabled, setCleanAudioEnabled] = useState(false);
  const [cleaningAudio, setCleaningAudio] = useState(false);
  const videoRef = useRef(null);
  const captionPreviewRef = useRef(null);

  // Generate captions from script (uses original text - no transcription errors)
  // NOTE: This has estimated timing - better to use "Fix Spelling" after transcription
  const handleUseScript = () => {
    if (!scenes.length) return;
    let currentStart = 0;
    const scriptCaptions = [];

    scenes.forEach((scene) => {
      const words = scene.dialogue.split(' ');
      const duration = scene.duration_seconds || 6;
      const wordsPerSecond = words.length / duration;

      // Split into ~3-4 word chunks for readable captions
      const chunkSize = 4;
      for (let i = 0; i < words.length; i += chunkSize) {
        const chunk = words.slice(i, i + chunkSize).join(' ');
        const chunkDuration = chunk.split(' ').length / wordsPerSecond;
        scriptCaptions.push({
          start: currentStart,
          end: currentStart + chunkDuration,
          text: chunk.toUpperCase(),
        });
        currentStart += chunkDuration;
      }
    });

    setCaptions(scriptCaptions);
  };

  // Fix spelling in transcribed captions using script text (keeps Whisper timing)
  const handleFixSpelling = () => {
    if (!scenes.length || !captions.length) return;

    // Get all script words
    const scriptText = scenes.map(s => s.dialogue).join(' ').toUpperCase();
    const scriptWords = scriptText.split(/\s+/);

    // Map transcribed words to script words by position
    let scriptWordIndex = 0;
    const fixedCaptions = captions.map(cap => {
      const capWords = cap.text.split(/\s+/);
      const fixedWords = capWords.map(() => {
        if (scriptWordIndex < scriptWords.length) {
          return scriptWords[scriptWordIndex++];
        }
        return '';
      }).filter(w => w);

      return {
        ...cap,
        text: fixedWords.join(' ') || cap.text,
      };
    });

    setCaptions(fixedCaptions);
  };

  // Get current caption based on video time
  const currentCaption = captions.find(c => currentTime >= c.start && currentTime <= c.end);

  const handleTimeUpdate = () => {
    if (videoRef.current) {
      setCurrentTime(videoRef.current.currentTime);
    }
  };

  // Scroll to current caption in the list
  useEffect(() => {
    if (currentCaption) {
      const index = captions.indexOf(currentCaption);
      const el = document.getElementById(`caption-${index}`);
      if (el) {
        el.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      }
    }
  }, [currentCaption]);

  const handleTranscribe = async () => {
    setTranscribing(true);
    try {
      const result = await api.transcribeVideo(videoName);
      setCaptions(result.segments || []);
    } catch (e) {
      alert("Transcription failed: " + e.message);
    }
    setTranscribing(false);
  };

  const handleCaptionChange = (index, text) => {
    setCaptions(prev => prev.map((c, i) => i === index ? { ...c, text } : c));
  };

  const handleDelete = (index) => {
    setCaptions(prev => prev.filter((_, i) => i !== index));
  };

  const handleBurn = async () => {
    setBurning(true);
    try {
      let videoPath = videoName;

      // Clean audio first if enabled
      if (cleanAudioEnabled) {
        setCleaningAudio(true);
        const cleanResult = await api.cleanAudio({ videoPath: videoName });
        videoPath = cleanResult.output_path;
        setCleaningAudio(false);
      }

      const preset = CAPTION_PRESETS.find(p => p.id === selectedPreset) || CAPTION_PRESETS[0];
      const result = await api.burnCaptions({
        videoPath,
        captions: captions.map((c, i) => ({ index: i, start: c.start, end: c.end, text: c.text })),
        style: selectedPreset,
        timingOffset,
        captionPosition,
        captionScale,
        highlightColor: preset.colors.highlight,
      });
      onCaptionComplete?.(result);
    } catch (e) {
      alert("Failed to burn captions: " + e.message);
    }
    setBurning(false);
    setCleaningAudio(false);
  };

  const formatTime = (t) => `${Math.floor(t / 60)}:${Math.floor(t % 60).toString().padStart(2, '0')}`;

  // Style presets for caption preview
  const stylePresets = {
    viral: { fontSize: 32, fontWeight: 900, color: "#fff", textTransform: "uppercase", letterSpacing: 1 },
    bold: { fontSize: 24, fontWeight: 700, color: "#fff", textShadow: "2px 2px 4px rgba(0,0,0,0.8)" },
    minimal: { fontSize: 18, fontWeight: 500, color: "#fff", textShadow: "1px 1px 2px rgba(0,0,0,0.6)" },
  };

  // Viral style renders with highlight
  const renderViralCaption = (text) => {
    return (
      <span style={{
        display: "inline-block",
        background: "linear-gradient(135deg, #F59E0B 0%, #EA580C 100%)",
        padding: "8px 20px",
        borderRadius: 8,
        fontSize: 32,
        fontWeight: 900,
        color: "#fff",
        textTransform: "uppercase",
        letterSpacing: 1,
        boxShadow: "0 4px 20px rgba(245,158,11,0.4)",
      }}>
        {text}
      </span>
    );
  };

  return (
    <div style={{ marginTop: 32, background: "#1a1a1a", borderRadius: 12, overflow: "hidden" }}>
      {/* Video Preview with Caption Overlay */}
      {captions.length > 0 && (
        <div style={{ position: "relative", background: "#000" }}>
          <video
            ref={videoRef}
            src={videoUrl}
            controls
            onTimeUpdate={handleTimeUpdate}
            style={{ width: "100%", maxHeight: 400, display: "block" }}
          />
          {/* Caption Overlay */}
          {currentCaption && (
            <div style={{
              position: "absolute",
              bottom: 60,
              left: 0,
              right: 0,
              textAlign: "center",
              padding: "0 20px",
              pointerEvents: "none",
            }}>
              {style === "viral" ? (
                renderViralCaption(currentCaption.text)
              ) : (
                <span style={{
                  ...stylePresets[style],
                  display: "inline-block",
                  padding: "8px 16px",
                  borderRadius: 4,
                }}>
                  {currentCaption.text}
                </span>
              )}
            </div>
          )}
        </div>
      )}

      {/* Header */}
      <div style={{ padding: "16px 20px", background: "#222", borderBottom: "1px solid #333", display: "flex", alignItems: "center", justifyContent: "space-between" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <FileText size={18} color={C.amber} />
          <span style={{ fontSize: 14, fontWeight: 600, color: C.text }}>Captions</span>
          {captions.length > 0 && <Badge color="green">{captions.length} segments</Badge>}
        </div>
        {captions.length > 0 && (
          <div style={{ display: "flex", gap: 4 }}>
            {["viral", "bold", "minimal"].map(s => (
              <button key={s} onClick={() => setStyle(s)} style={{
                padding: "6px 12px", borderRadius: 6, fontSize: 11, fontWeight: 600, cursor: "pointer",
                background: style === s ? C.amberBg : "transparent",
                color: style === s ? C.amber : C.textDim,
                border: "1px solid " + (style === s ? "rgba(245,158,11,0.25)" : C.border),
                fontFamily: "inherit", textTransform: "capitalize",
              }}>{s}</button>
            ))}
          </div>
        )}
      </div>

      {/* Content */}
      <div style={{ padding: 20 }}>
        {captions.length === 0 ? (
          <div style={{ textAlign: "center", padding: "40px 0" }}>
            <p style={{ fontSize: 13, color: C.textDim, marginBottom: 16 }}>Transcribe audio for accurate timing, then fix spelling from script</p>
            <div style={{ display: "flex", gap: 12, justifyContent: "center", flexWrap: "wrap" }}>
              <button onClick={handleTranscribe} disabled={transcribing} style={{
                padding: "12px 24px",
                background: transcribing ? "rgba(255,255,255,0.1)" : "linear-gradient(135deg, #F59E0B, #EA580C)",
                border: "none", borderRadius: 8,
                color: transcribing ? C.textDim : "#000",
                fontSize: 13, fontWeight: 600,
                cursor: transcribing ? "default" : "pointer",
                display: "inline-flex", alignItems: "center", gap: 8, fontFamily: "inherit",
              }}>
                {transcribing ? <><Loader2 size={14} style={{ animation: "spin 1s linear infinite" }} /> Transcribing...</> : <><Mic size={14} /> Transcribe Audio</>}
              </button>
            </div>
            <p style={{ fontSize: 11, color: C.textFaint, marginTop: 12 }}>After transcribing, click "Fix Spelling" to correct text using your script</p>
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 8, maxHeight: 350, overflow: "auto" }}>
            {captions.map((cap, i) => {
              const isActive = currentCaption === cap;
              return (
                <div
                  key={i}
                  id={`caption-${i}`}
                  onClick={() => videoRef.current && (videoRef.current.currentTime = cap.start)}
                  style={{
                    display: "flex", alignItems: "center", gap: 12, padding: "8px 12px",
                    background: isActive ? "rgba(245,158,11,0.15)" : "rgba(255,255,255,0.03)",
                    borderRadius: 8,
                    border: "1px solid " + (isActive ? C.amber : C.border),
                    cursor: "pointer",
                    transition: "all 0.15s ease",
                  }}
                >
                  <span style={{ fontSize: 10, color: isActive ? C.amber : C.textFaint, fontFamily: "monospace", minWidth: 70 }}>{formatTime(cap.start)}-{formatTime(cap.end)}</span>
                  {editingIndex === i ? (
                    <input type="text" value={cap.text} onChange={(e) => handleCaptionChange(i, e.target.value)} onBlur={() => setEditingIndex(null)} onKeyDown={(e) => e.key === "Enter" && setEditingIndex(null)} autoFocus onClick={(e) => e.stopPropagation()} style={{ flex: 1, background: "rgba(255,255,255,0.1)", border: "1px solid " + C.amber, borderRadius: 4, padding: "4px 8px", color: C.text, fontSize: 12, fontFamily: "inherit", outline: "none" }} />
                  ) : (
                    <span style={{ flex: 1, fontSize: 12, color: isActive ? C.text : C.textMuted, cursor: "text" }} onClick={(e) => { e.stopPropagation(); setEditingIndex(i); }}>{cap.text}</span>
                  )}
                  <button onClick={(e) => { e.stopPropagation(); handleDelete(i); }} style={{ background: "none", border: "none", color: "#666", cursor: "pointer", padding: 4 }}><X size={14} /></button>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Footer */}
      {captions.length > 0 && (
        <div style={{ padding: "16px 20px", background: "#222", borderTop: "1px solid #333" }}>

          {/* Caption Style Presets - VEED style */}
          <div style={{ marginBottom: 20 }}>
            <div style={{ fontSize: 11, color: C.textDim, marginBottom: 10 }}>Caption Style</div>
            <div style={{ display: "flex", gap: 8, overflowX: "auto", paddingBottom: 8 }}>
              {CAPTION_PRESETS.map((preset) => (
                <button
                  key={preset.id}
                  onClick={() => setSelectedPreset(preset.id)}
                  style={{
                    flex: "0 0 auto",
                    width: 100,
                    padding: "12px 8px",
                    background: selectedPreset === preset.id ? "rgba(245,158,11,0.15)" : "#333",
                    border: selectedPreset === preset.id ? "2px solid " + C.amber : "2px solid transparent",
                    borderRadius: 8,
                    cursor: "pointer",
                    textAlign: "center",
                  }}
                >
                  {/* Preview text */}
                  <div style={{
                    fontSize: 11,
                    fontWeight: preset.font === "bold" ? 700 : 400,
                    marginBottom: 6,
                    display: "flex",
                    justifyContent: "center",
                    gap: 4,
                  }}>
                    <span style={{ color: preset.colors.main }}>for</span>
                    <span style={{ color: preset.colors.highlight, fontStyle: preset.id === "handwritten" ? "italic" : "normal" }}>energy</span>
                  </div>
                  {/* Preset name */}
                  <div style={{ fontSize: 10, color: selectedPreset === preset.id ? C.amber : C.textMuted }}>
                    {preset.name}
                  </div>
                </button>
              ))}
            </div>
          </div>

          {/* Timing Offset Slider */}
          <div style={{ marginBottom: 16 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
              <span style={{ fontSize: 11, color: C.textDim }}>Timing Offset</span>
              <span style={{ fontSize: 11, color: C.amber, fontFamily: "monospace" }}>{timingOffset > 0 ? '+' : ''}{timingOffset.toFixed(1)}s</span>
            </div>
            <input
              type="range"
              min="-2"
              max="2"
              step="0.1"
              value={timingOffset}
              onChange={(e) => setTimingOffset(parseFloat(e.target.value))}
              style={{ width: "100%", accentColor: C.amber }}
            />
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 10, color: C.textFaint, marginTop: 4 }}>
              <span>Earlier (-2s)</span>
              <button onClick={() => setTimingOffset(0)} style={{ background: "none", border: "none", color: C.textDim, fontSize: 10, cursor: "pointer", textDecoration: "underline" }}>Reset</button>
              <span>Later (+2s)</span>
            </div>
          </div>

          {/* Caption Preview - Draggable & Resizable */}
          <div style={{ marginBottom: 16 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
              <span style={{ fontSize: 11, color: C.textDim }}>Caption Position & Size</span>
              <button onClick={() => { setCaptionPosition(350); setCaptionScale(100); }} style={{ background: "none", border: "none", color: C.textDim, fontSize: 10, cursor: "pointer", textDecoration: "underline" }}>Reset</button>
            </div>

            {/* Visual Preview */}
            <div
              ref={captionPreviewRef}
              style={{
                position: "relative",
                width: "100%",
                maxWidth: 200,
                aspectRatio: "9/16",
                background: "#000",
                borderRadius: 8,
                overflow: "hidden",
                margin: "0 auto 12px",
              }}
            >
              {/* Mini video thumbnail */}
              <video src={videoUrl} style={{ width: "100%", height: "100%", objectFit: "cover", pointerEvents: "none" }} muted />

              {/* Draggable caption preview */}
              <div
                style={{
                  position: "absolute",
                  left: "50%",
                  bottom: `${(captionPosition / 1920) * 100}%`,
                  transform: "translateX(-50%)",
                }}
              >
                <div
                  style={{
                    position: "relative",
                    border: "1px dashed rgba(255,255,255,0.6)",
                    borderRadius: 4,
                    padding: 2,
                  }}
                >
                  <div
                    style={{
                      background: "transparent",
                      color: (CAPTION_PRESETS.find(p => p.id === selectedPreset) || CAPTION_PRESETS[0]).colors.highlight,
                      padding: "2px 6px",
                      fontFamily: "Arial Black, sans-serif",
                      fontSize: 8 * captionScale / 100,
                      fontWeight: "bold",
                      textAlign: "center",
                      textShadow: "1px 1px 2px #000, -1px -1px 2px #000",
                      cursor: "grab",
                      userSelect: "none",
                      whiteSpace: "nowrap",
                    }}
                    onMouseDown={(e) => {
                      e.preventDefault();
                      setIsDraggingCaption(true);
                      const container = captionPreviewRef.current;
                      const rect = container.getBoundingClientRect();

                      const onMouseMove = (e) => {
                        const y = rect.bottom - e.clientY;
                        const percent = y / rect.height;
                        const newPos = Math.max(50, Math.min(800, Math.round(percent * 1920)));
                        setCaptionPosition(newPos);
                      };

                      const onMouseUp = () => {
                        setIsDraggingCaption(false);
                        window.removeEventListener("mousemove", onMouseMove);
                        window.removeEventListener("mouseup", onMouseUp);
                      };

                      window.addEventListener("mousemove", onMouseMove);
                      window.addEventListener("mouseup", onMouseUp);
                    }}
                  >
                    SAMPLE CAPTION
                  </div>

                  {/* Resize handle */}
                  <div
                    style={{
                      position: "absolute",
                      right: -6,
                      top: "50%",
                      transform: "translateY(-50%)",
                      width: 6,
                      height: 16,
                      background: "white",
                      border: "1px solid #333",
                      borderRadius: 2,
                      cursor: "ew-resize",
                    }}
                    onMouseDown={(e) => {
                      e.preventDefault();
                      e.stopPropagation();
                      const startX = e.clientX;
                      const startScale = captionScale;

                      const onMouseMove = (e) => {
                        const deltaX = e.clientX - startX;
                        const newScale = Math.max(50, Math.min(150, startScale + deltaX * 2));
                        setCaptionScale(Math.round(newScale));
                      };

                      const onMouseUp = () => {
                        window.removeEventListener("mousemove", onMouseMove);
                        window.removeEventListener("mouseup", onMouseUp);
                      };

                      window.addEventListener("mousemove", onMouseMove);
                      window.addEventListener("mouseup", onMouseUp);
                    }}
                  />
                </div>
              </div>

              {/* Hint */}
              <div style={{ position: "absolute", bottom: 4, left: "50%", transform: "translateX(-50%)", fontSize: 7, color: "rgba(255,255,255,0.5)", background: "rgba(0,0,0,0.5)", padding: "2px 4px", borderRadius: 2 }}>
                Drag to move
              </div>
            </div>

            {/* Size slider */}
            <div style={{ display: "flex", alignItems: "center", gap: 8, justifyContent: "center" }}>
              <span style={{ fontSize: 10, color: C.textDim }}>Size:</span>
              <input
                type="range"
                min="50"
                max="150"
                step="5"
                value={captionScale}
                onChange={(e) => setCaptionScale(parseInt(e.target.value))}
                style={{ width: 100, accentColor: C.amber }}
              />
              <span style={{ fontSize: 10, color: C.textMuted, fontFamily: "monospace" }}>{captionScale}%</span>
            </div>
          </div>

          {/* Audio Cleaning Toggle */}
          <div style={{ marginBottom: 16, display: "flex", alignItems: "center", gap: 12 }}>
            <label style={{ display: "flex", alignItems: "center", gap: 8, cursor: "pointer" }}>
              <input
                type="checkbox"
                checked={cleanAudioEnabled}
                onChange={(e) => setCleanAudioEnabled(e.target.checked)}
                style={{ width: 16, height: 16, accentColor: C.amber }}
              />
              <span style={{ fontSize: 12, color: C.textMuted }}>Clean audio</span>
            </label>
            <span style={{ fontSize: 10, color: C.textFaint }}>(reduces noise, normalizes volume)</span>
          </div>

          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <div style={{ display: "flex", gap: 8 }}>
              {scenes.length > 0 && (
                <button onClick={handleFixSpelling} style={{ padding: "6px 12px", background: "rgba(245,158,11,0.15)", border: "1px solid rgba(245,158,11,0.3)", borderRadius: 6, color: "#F59E0B", fontSize: 11, cursor: "pointer", display: "flex", alignItems: "center", gap: 6, fontFamily: "inherit" }}>
                  <FileText size={12} /> Fix Spelling
                </button>
              )}
              <button onClick={handleTranscribe} disabled={transcribing} style={{ padding: "6px 12px", background: "rgba(255,255,255,0.05)", border: "1px solid " + C.border, borderRadius: 6, color: C.textDim, fontSize: 11, cursor: "pointer", display: "flex", alignItems: "center", gap: 6, fontFamily: "inherit" }}>
                <RefreshCw size={12} /> Re-transcribe
              </button>
            </div>
            <button onClick={handleBurn} disabled={burning || cleaningAudio} style={{
              padding: "10px 24px", background: (burning || cleaningAudio) ? "rgba(255,255,255,0.1)" : "#2dd4bf",
              border: "none", borderRadius: 8, color: (burning || cleaningAudio) ? C.textDim : "#000",
              fontSize: 13, fontWeight: 600, cursor: (burning || cleaningAudio) ? "default" : "pointer",
              display: "flex", alignItems: "center", gap: 8, fontFamily: "inherit",
            }}>
              {cleaningAudio ? <><Loader2 size={14} style={{ animation: "spin 1s linear infinite" }} /> Cleaning Audio...</> : burning ? <><Loader2 size={14} style={{ animation: "spin 1s linear infinite" }} /> Applying...</> : <><Sparkles size={14} /> Apply Captions</>}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

function S5Stitch({ scenes, clips, expandedClips, onStitchClips, stitchingClips, stitchProgress, stitchedVideo, onTrimComplete, trimmedVideo, onCaptionComplete, captionedVideo, voices, onVoiceConvert, convertingVoice, voiceConvertedVideo, onSpeedUp, speedingUp, speedUpVideo }) {
  const [clipTrimPoints, setClipTrimPoints] = useState({});
  const [crossfade, setCrossfade] = useState(0);  // Default 0 = hard cuts
  const [selectedVoice, setSelectedVoice] = useState("21m00Tcm4TlvDq8ikWAM");  // Rachel
  const [selectedSpeed, setSelectedSpeed] = useState(1.25);

  // Extract filename from stitchedVideo URL
  const stitchedVideoFilename = stitchedVideo ? stitchedVideo.split('/').pop().split('?')[0] : "stitched.mp4";

  // Match clips to expanded clips (handles split clips like scene_01a, scene_01b)
  const clipsWithData = clips.map(c => {
    const clipId = c.name.replace('.mp4', '');
    const expandedData = expandedClips.find(ec => ec.clip_id === clipId);
    return { ...c, ...expandedData, clip_id: clipId };
  }).sort((a, b) => {
    // Sort by clip_id to maintain order (scene_01a, scene_01b, scene_02a, etc.)
    return a.clip_id.localeCompare(b.clip_id);
  });

  const allReady = clipsWithData.length > 0 && expandedClips.length > 0 && clipsWithData.length >= expandedClips.length;
  const readyCount = clipsWithData.length;
  const totalNeeded = expandedClips.length || scenes.length;

  const handleTrimChange = (clipId, points) => {
    setClipTrimPoints(prev => ({ ...prev, [clipId]: points }));
  };

  const handleStitchWithTrims = () => {
    // Pass trim points and crossfade to the stitch function
    onStitchClips(clipTrimPoints, crossfade);
  };

  // Calculate total duration with trims
  const totalDuration = clipsWithData.reduce((sum, c) => {
    const trim = clipTrimPoints[c.clip_id];
    if (trim) {
      return sum + (trim.out - trim.in);
    }
    return sum + (c.duration || 4);
  }, 0);

  return (
    <div>
      <Label>Stitch Video</Label>
      <p style={{ fontSize: 12, color: C.textDim, marginBottom: 24 }}>Trim glitchy parts from clips, then combine into final video</p>

      {/* Clip Trim Cards */}
      {clipsWithData.length > 0 && (
        <div style={{ marginBottom: 24 }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
            <div style={{ fontSize: 11, fontWeight: 700, color: C.textDim, textTransform: "uppercase", letterSpacing: 1 }}>
              Trim Clips ({clipsWithData.length} clips • {totalDuration.toFixed(1)}s total)
            </div>
            <button
              onClick={() => setClipTrimPoints({})}
              style={{ fontSize: 10, color: C.textFaint, background: "none", border: "none", cursor: "pointer", textDecoration: "underline" }}
            >
              Reset All
            </button>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {clipsWithData.map(clip => (
              <ClipTrimCard
                key={clip.clip_id}
                clip={clip}
                clipUrl={`http://localhost:8000${clip.url}`}
                trimPoints={clipTrimPoints[clip.clip_id]}
                onTrimChange={(points) => handleTrimChange(clip.clip_id, points)}
              />
            ))}
          </div>
        </div>
      )}

      {/* No clips yet - show scenes */}
      {clipsWithData.length === 0 && scenes.length > 0 && (
        <div style={{ marginBottom: 24, padding: 20, borderRadius: 14, background: C.card, border: "1px solid " + C.border }}>
          <div style={{ fontSize: 11, fontWeight: 700, color: C.textDim, textTransform: "uppercase", letterSpacing: 1, marginBottom: 12 }}>Waiting for clips ({scenes.length} scenes)</div>
          <p style={{ fontSize: 12, color: C.textFaint }}>Generate clips in the previous step first</p>
        </div>
      )}

      {/* Crossfade Setting */}
      <div style={{ marginBottom: 16, padding: 16, borderRadius: 12, background: C.card, border: "1px solid " + C.border }}>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 8 }}>
          <span style={{ fontSize: 12, fontWeight: 600, color: C.textMuted }}>Crossfade Transition</span>
          <span style={{ fontSize: 11, color: C.amber, fontFamily: "monospace" }}>{crossfade.toFixed(1)}s</span>
        </div>
        <input
          type="range"
          min={0}
          max={1}
          step={0.1}
          value={crossfade}
          onChange={(e) => setCrossfade(parseFloat(e.target.value))}
          style={{ width: "100%", accentColor: C.amber }}
        />
        <div style={{ display: "flex", justifyContent: "space-between", fontSize: 9, color: C.textFaint, marginTop: 4 }}>
          <span>Hard cut</span>
          <span>Smooth blend</span>
        </div>
      </div>

      {/* Stitch Button */}
      <div style={{ padding: 20, borderRadius: 14, background: allReady ? "rgba(16,185,129,0.06)" : C.card, border: "1px solid " + (allReady ? C.greenBorder : C.border) }}>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <div>
            <div style={{ fontSize: 14, fontWeight: 600, color: C.text }}>
              {allReady ? "Ready to Stitch" : `${readyCount}/${totalNeeded} clips ready`}
            </div>
            <div style={{ fontSize: 11, color: C.textDim, marginTop: 4 }}>
              {allReady
                ? `Combine ${clipsWithData.length} clips with ${crossfade > 0 ? crossfade.toFixed(1) + 's crossfade' : 'hard cuts'}`
                : "Generate all clips first"}
            </div>
          </div>
          <Btn size="sm" icon={<Video size={12} />} onClick={handleStitchWithTrims} loading={stitchingClips} disabled={!allReady}>
            {stitchingClips ? (stitchProgress > 0 ? `Stitching ${stitchProgress}%` : "Starting...") : "Stitch Videos"}
          </Btn>
        </div>
      </div>

      {/* Stitched Video Preview - hide when voice converted exists */}
      {stitchedVideo && !voiceConvertedVideo && (
        <div style={{ marginTop: 24, padding: 20, borderRadius: 14, background: C.card, border: "1px solid " + C.greenBorder }}>
          <div style={{ fontSize: 11, fontWeight: 700, color: C.green, textTransform: "uppercase", letterSpacing: 1, marginBottom: 12 }}>Stitched Video</div>
          <video src={stitchedVideo} controls preload="metadata" style={{ width: "100%", borderRadius: 10, maxHeight: 500 }} />
          <a href={stitchedVideo} download="stitched.mp4" style={{ display: "inline-flex", alignItems: "center", gap: 6, marginTop: 12, fontSize: 12, color: C.amber, textDecoration: "none" }}>
            <Download size={12} /> Download Video
          </a>
        </div>
      )}

      {/* Voice Conversion - ElevenLabs */}
      {stitchedVideo && !voiceConvertedVideo && (
        <div style={{ marginTop: 16, padding: 20, borderRadius: 14, background: C.card, border: "1px solid " + C.border }}>
          <div style={{ fontSize: 11, fontWeight: 700, color: C.textDim, textTransform: "uppercase", letterSpacing: 1, marginBottom: 12 }}>
            <Mic size={12} style={{ marginRight: 6, verticalAlign: "middle" }} />
            Voice Enhancement (ElevenLabs)
          </div>
          <p style={{ fontSize: 11, color: C.textFaint, marginBottom: 12 }}>
            Convert the Veo voice to a consistent, natural-sounding ElevenLabs voice while preserving lip sync.
          </p>
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <select
              value={selectedVoice}
              onChange={(e) => setSelectedVoice(e.target.value)}
              style={{
                flex: 1, padding: "8px 12px", borderRadius: 8, border: "1px solid " + C.border,
                background: "rgba(255,255,255,0.03)", color: C.text, fontSize: 12, fontFamily: "inherit"
              }}
            >
              {(voices || []).map(v => (
                <option key={v.id} value={v.id}>{v.name} - {v.style}</option>
              ))}
            </select>
            <Btn
              size="sm"
              variant="ghost"
              icon={<Play size={12} />}
              onClick={() => {
                const audio = new Audio(`http://localhost:8000/api/voice/preview/${selectedVoice}`);
                audio.play();
              }}
            >
              Preview
            </Btn>
            <Btn
              size="sm"
              icon={<Mic size={12} />}
              onClick={() => onVoiceConvert(stitchedVideo.replace("http://localhost:8000", "").split('?')[0], selectedVoice)}
              loading={convertingVoice}
            >
              {convertingVoice ? "Converting..." : "Convert Voice"}
            </Btn>
          </div>
        </div>
      )}

      {/* Voice Converted Video */}
      {voiceConvertedVideo && !speedUpVideo && (
        <div style={{ marginTop: 16, padding: 20, borderRadius: 14, background: C.card, border: "1px solid " + C.blueBorder }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <Mic size={16} color={C.blue} />
              <span style={{ fontSize: 14, fontWeight: 700, color: C.blue }}>Voice Enhanced</span>
            </div>
            <button
              onClick={() => onVoiceConvert(stitchedVideo.replace("http://localhost:8000", "").split('?')[0], selectedVoice)}
              disabled={convertingVoice}
              style={{
                padding: "4px 10px",
                background: "rgba(255,255,255,0.05)",
                border: "1px solid " + C.border,
                borderRadius: 6,
                color: C.textMuted,
                fontSize: 11,
                cursor: convertingVoice ? "default" : "pointer",
                display: "flex",
                alignItems: "center",
                gap: 4,
                fontFamily: "inherit",
              }}
            >
              <RefreshCw size={10} /> {convertingVoice ? "Converting..." : "Redo Voice"}
            </button>
          </div>
          <video src={`http://localhost:8000${voiceConvertedVideo.url}`} controls preload="metadata" style={{ width: "100%", borderRadius: 10, maxHeight: 500 }} />

          {/* Speed Up Option */}
          <div style={{ display: "flex", alignItems: "center", gap: 12, marginTop: 16, padding: 12, borderRadius: 8, background: "rgba(255,255,255,0.03)" }}>
            <span style={{ fontSize: 11, color: C.textDim }}>Speed up:</span>
            <select
              value={selectedSpeed}
              onChange={(e) => setSelectedSpeed(parseFloat(e.target.value))}
              style={{
                padding: "6px 10px", borderRadius: 6, border: "1px solid " + C.border,
                background: "rgba(255,255,255,0.03)", color: C.text, fontSize: 11, fontFamily: "inherit"
              }}
            >
              <option value={1.1}>1.1x</option>
              <option value={1.25}>1.25x</option>
              <option value={1.5}>1.5x</option>
              <option value={1.75}>1.75x</option>
              <option value={2}>2x</option>
            </select>
            <Btn
              size="sm"
              icon={<Zap size={12} />}
              onClick={() => onSpeedUp(voiceConvertedVideo.url, selectedSpeed)}
              loading={speedingUp}
            >
              {speedingUp ? "Processing..." : "Apply Speed"}
            </Btn>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 12, marginTop: 12 }}>
            <a href={`http://localhost:8000${voiceConvertedVideo.url}`} download="voiced.mp4" style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 12, color: C.amber, textDecoration: "none" }}>
              <Download size={12} /> Download Voice Enhanced
            </a>
            <a href={stitchedVideo} download="stitched.mp4" style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 12, color: C.textDim, textDecoration: "none" }}>
              <Download size={12} /> Original (no voice change)
            </a>
          </div>
        </div>
      )}

      {/* Sped Up Video */}
      {speedUpVideo && (
        <div style={{ marginTop: 16, padding: 20, borderRadius: 14, background: C.card, border: "1px solid " + C.greenBorder }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 12 }}>
            <Zap size={16} color={C.green} />
            <span style={{ fontSize: 14, fontWeight: 700, color: C.green }}>Speed Enhanced ({speedUpVideo.speed}x)</span>
          </div>
          <video src={`http://localhost:8000${speedUpVideo.url}`} controls preload="metadata" style={{ width: "100%", borderRadius: 10, maxHeight: 500 }} />
          <div style={{ display: "flex", alignItems: "center", gap: 12, marginTop: 12 }}>
            <button
              onClick={() => {
                const a = document.createElement('a');
                a.href = `http://localhost:8000${speedUpVideo.url}`;
                a.download = `video_${speedUpVideo.speed}x.mp4`;
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
              }}
              style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 12, color: C.amber, background: "none", border: "none", cursor: "pointer", padding: 0 }}
            >
              <Download size={12} /> Download {speedUpVideo.speed}x Video
            </button>
            {voiceConvertedVideo?.url && (
              <button
                onClick={() => {
                  const a = document.createElement('a');
                  a.href = `http://localhost:8000${voiceConvertedVideo.url}`;
                  a.download = "voiced.mp4";
                  document.body.appendChild(a);
                  a.click();
                  document.body.removeChild(a);
                }}
                style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 12, color: C.textDim, background: "none", border: "none", cursor: "pointer", padding: 0 }}
              >
                <Download size={12} /> Original Speed
              </button>
            )}
          </div>
        </div>
      )}

      {/* Trimmed Video Result */}
      {trimmedVideo && (
        <div style={{ marginTop: 24, padding: 20, borderRadius: 14, background: C.card, border: "1px solid " + C.greenBorder }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 12 }}>
            <Check size={16} color={C.green} />
            <span style={{ fontSize: 14, fontWeight: 700, color: C.green }}>Trimmed Video Ready</span>
          </div>
          <video src={`http://localhost:8000${trimmedVideo.url}`} controls style={{ width: "100%", borderRadius: 10, maxHeight: 500 }} />
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginTop: 12 }}>
            <div style={{ fontSize: 11, color: C.textDim }}>
              Original: {trimmedVideo.original_duration?.toFixed(1)}s → Trimmed: {trimmedVideo.new_duration?.toFixed(1)}s
            </div>
            <a href={`http://localhost:8000${trimmedVideo.url}`} download={trimmedVideo.output} style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 12, color: C.amber, textDecoration: "none" }}>
              <Download size={12} /> Download Trimmed
            </a>
          </div>
        </div>
      )}

      {/* Video Trimmer - show after stitching */}
      {stitchedVideo && (
        <VideoTrimmer
          videoUrl={stitchedVideo}
          videoName={stitchedVideoFilename}
          onTrimComplete={onTrimComplete}
        />
      )}

    </div>
  );
}

// ─── B-Roll Generator Component ─────────────────────────────────────────────
function BRollGenerator({ currentVideo, currentVideoName, scriptId, captions = [] }) {
  const [analyzing, setAnalyzing] = useState(false);
  const [suggestions, setSuggestions] = useState([]);
  const [analysisError, setAnalysisError] = useState(null);
  const [generatingSet, setGeneratingSet] = useState(new Set()); // Track multiple generating indices
  const [generatedImages, setGeneratedImages] = useState({}); // { suggestionIdx: imageResult }
  const [selectedSuggestion, setSelectedSuggestion] = useState(null);
  const [applying, setApplying] = useState(false);
  const [brollVideo, setBrollVideo] = useState(null);
  const [showManual, setShowManual] = useState(false); // Hide custom prompt by default
  const [manualPrompt, setManualPrompt] = useState("");
  const [brollSize, setBrollSize] = useState(50); // Percentage of screen height
  const [brollPosition, setBrollPosition] = useState("bottom"); // top, center, bottom
  const [brollAnimate, setBrollAnimate] = useState("zoom_in"); // none, zoom_in, zoom_out, pan_left, pan_right
  const [brollType, setBrollType] = useState("video"); // "image" or "video"
  const [showLibrary, setShowLibrary] = useState(false);
  const [library, setLibrary] = useState([]);
  const [loadingLibrary, setLoadingLibrary] = useState(false);
  const [previewItem, setPreviewItem] = useState(null); // For full-screen preview modal

  // Load library
  const loadLibrary = async () => {
    setLoadingLibrary(true);
    try {
      const result = await api.getBrollLibrary();
      setLibrary(result.items || []);
    } catch (e) {
      console.error("Failed to load library:", e);
    }
    setLoadingLibrary(false);
  };

  // Load library on mount and when we generate new items
  useEffect(() => {
    loadLibrary();
  }, []);

  // Can analyze if we have a script, captions, or a video to transcribe
  const canAnalyze = scriptId || (captions && captions.length > 0) || currentVideoName;

  // Don't auto-analyze - let user click the button (transcription can be slow)
  // useEffect removed to prevent auto-running

  const handleAnalyze = async () => {
    setAnalyzing(true);
    setAnalysisError(null);

    try {
      let captionsToUse = captions;
      let totalDuration = captions?.length > 0 ? Math.max(...captions.map(c => c.end || 0)) : null;

      // If no script and no captions, transcribe the video first
      if (!scriptId && (!captions || captions.length === 0) && currentVideoName) {
        try {
          const transcribeResult = await api.transcribeVideo(currentVideoName);
          captionsToUse = transcribeResult.segments || [];
          totalDuration = captionsToUse.length > 0 ? Math.max(...captionsToUse.map(c => c.end || 0)) : 30;
        } catch (e) {
          console.error("Transcription failed:", e);
          setAnalysisError("Failed to transcribe video: " + e.message);
          setAnalyzing(false);
          return;
        }
      }

      // Now analyze with whatever we have
      if (!scriptId && (!captionsToUse || captionsToUse.length === 0)) {
        setAnalysisError("No content to analyze. Please transcribe the video first.");
        setAnalyzing(false);
        return;
      }

      const result = await api.analyzeBrollFromScript({
        scriptId,
        captions: captionsToUse?.length > 0 ? captionsToUse : null,
        totalDuration,
      });
      setSuggestions(result.suggestions || []);
      if (!result.suggestions || result.suggestions.length === 0) {
        setAnalysisError("No B-roll suggestions generated");
      }
    } catch (e) {
      console.error("B-roll analysis failed:", e);
      setAnalysisError(e.message || "Analysis failed");
    }
    setAnalyzing(false);
  };

  const handleGenerateForSuggestion = async (suggestion, idx) => {
    // Add to generating set (allows multiple parallel generations)
    setGeneratingSet(prev => new Set([...prev, idx]));
    try {
      let result;
      // Auto-detect: use definition for medical skill, or if explicitly selected
      const useDefinition = brollType === "definition" ||
        (suggestion.skill === "medical" && brollType !== "image" && brollType !== "video");

      if (useDefinition) {
        // For definition cards, extract title and definition from suggestion
        const title = suggestion.title || suggestion.skill_name || "DEFINITION";
        const definition = suggestion.definition || suggestion.reason || suggestion.prompt;
        result = await api.generateDefinitionCard({
          title: title.toUpperCase(),
          definition,
          duration: suggestion.duration || 4
        });
      } else if (brollType === "video") {
        result = await api.generateBrollVideo({
          prompt: suggestion.prompt,
          duration: 5,
          aspectRatio: "9:16"
        });
      } else {
        result = await api.generateBrollImage({ prompt: suggestion.prompt, style: "natural" });
      }
      setGeneratedImages(prev => ({ ...prev, [idx]: result }));
      setSelectedSuggestion({ ...suggestion, idx, image: result });
      loadLibrary(); // Refresh library after generating
    } catch (e) {
      alert(`Failed to generate ${brollType === "definition" ? "definition" : brollType}: ` + e.message);
    }
    // Remove from generating set
    setGeneratingSet(prev => {
      const next = new Set(prev);
      next.delete(idx);
      return next;
    });
  };

  const handleGenerateManual = async () => {
    if (!manualPrompt.trim()) return;
    setGeneratingSet(prev => new Set([...prev, -1]));
    try {
      let result;
      if (brollType === "definition") {
        // For manual definition, parse "TITLE: definition" format
        const colonIdx = manualPrompt.indexOf(":");
        let title, definition;
        if (colonIdx > 0) {
          title = manualPrompt.substring(0, colonIdx).trim().toUpperCase();
          definition = manualPrompt.substring(colonIdx + 1).trim();
        } else {
          title = "DEFINITION";
          definition = manualPrompt;
        }
        result = await api.generateDefinitionCard({ title, definition, duration: 4 });
      } else if (brollType === "video") {
        result = await api.generateBrollVideo({ prompt: manualPrompt, duration: 5, aspectRatio: "9:16" });
      } else {
        result = await api.generateBrollImage({ prompt: manualPrompt, style: "cinematic" });
      }
      const manualSuggestion = { prompt: manualPrompt, timestamp: 2, duration: 5, reason: "Custom B-roll", skill: "custom", skill_name: "Custom" };
      setSuggestions(prev => [manualSuggestion, ...prev]);
      setGeneratedImages(prev => ({ ...prev, [0]: result }));
      setSelectedSuggestion({ ...manualSuggestion, idx: 0, image: result });
      setManualPrompt("");
      loadLibrary();
    } catch (e) {
      alert(`Failed to generate ${brollType}: ` + e.message);
    }
    setGeneratingSet(prev => {
      const next = new Set(prev);
      next.delete(-1);
      return next;
    });
  };

  // Select B-roll from library
  const handleSelectFromLibrary = (libraryItem, suggestionIdx = null) => {
    const suggestion = suggestionIdx !== null && suggestions[suggestionIdx]
      ? suggestions[suggestionIdx]
      : { prompt: libraryItem.prompt, timestamp: 2, duration: 5, reason: "From library" };

    setGeneratedImages(prev => ({ ...prev, [suggestionIdx ?? 0]: libraryItem }));
    setSelectedSuggestion({ ...suggestion, idx: suggestionIdx ?? 0, image: libraryItem });
    setShowLibrary(false);
  };

  const handleApply = async () => {
    if (!selectedSuggestion?.image || !currentVideoName) return;
    setApplying(true);
    try {
      const result = await api.addBrollToVideo({
        videoPath: currentVideoName,
        imageUrl: `http://localhost:8000${selectedSuggestion.image.url}`,
        startTime: selectedSuggestion.timestamp,
        duration: selectedSuggestion.duration,
        sizePercent: brollSize,
        position: brollPosition,
        animate: brollAnimate,
      });
      setBrollVideo(result);
    } catch (e) {
      alert("Failed to add B-roll: " + e.message);
    }
    setApplying(false);
  };

  const formatTime = (t) => `${Math.floor(t / 60)}:${Math.floor(t % 60).toString().padStart(2, '0')}`;

  // Skill definitions with colors
  const SKILL_TYPES = {
    symptom: { label: "Symptom", color: "#f87171", bg: "rgba(239,68,68,0.2)" },
    medical: { label: "Medical", color: "#60a5fa", bg: "rgba(59,130,246,0.2)" },
    ingredient: { label: "Ingredient", color: "#4ade80", bg: "rgba(34,197,94,0.2)" },
    lifestyle: { label: "Lifestyle", color: "#fbbf24", bg: "rgba(251,191,36,0.2)" },
    product: { label: "Product", color: "#a78bfa", bg: "rgba(168,85,247,0.2)" },
  };

  // Auto-detect skill from prompt text
  const detectSkill = (prompt) => {
    const p = prompt.toLowerCase();
    if (p.includes("product") || p.includes("bottle") || p.includes("capsule") || p.includes("supplement") || p.includes("packaging")) return "product";
    if (p.includes("exhausted") || p.includes("tired") || p.includes("fog") || p.includes("insomnia") || p.includes("stress") || p.includes("anxiety") || p.includes("dark circles")) return "symptom";
    if (p.includes("thyroid") || p.includes("hormone") || p.includes("gland") || p.includes("3d") || p.includes("medical") || p.includes("cell") || p.includes("illustration")) return "medical";
    if (p.includes("food") || p.includes("nuts") || p.includes("salmon") || p.includes("eggs") || p.includes("meat") || p.includes("vegetable") || p.includes("brazil") || p.includes("liver") || p.includes("beef")) return "ingredient";
    if (p.includes("morning") || p.includes("energy") || p.includes("happy") || p.includes("smile") || p.includes("workout") || p.includes("glow") || p.includes("transform") || p.includes("stretch")) return "lifestyle";
    return "lifestyle"; // default
  };

  // Update suggestion skill
  const updateSuggestionSkill = (idx, newSkill) => {
    setSuggestions(prev => prev.map((s, i) => i === idx ? { ...s, skill: newSkill } : s));
  };

  return (
    <div style={{ marginTop: 32 }}>
      <Label>AI B-Roll Images</Label>
      <div style={{ padding: 20, borderRadius: 12, border: "1px solid " + C.border, background: C.card }}>

        {/* Analyze button - show when we can analyze and no suggestions yet */}
        {canAnalyze && suggestions.length === 0 && !analyzing && (
          <div style={{ marginBottom: 16, padding: 16, background: "rgba(245,158,11,0.08)", borderRadius: 10, border: "1px solid rgba(245,158,11,0.2)" }}>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 16 }}>
              <div>
                <div style={{ fontSize: 13, fontWeight: 600, color: C.text, marginBottom: 4 }}>Auto-generate B-roll ideas</div>
                <div style={{ fontSize: 11, color: C.textDim }}>
                  {scriptId ? "AI will analyze your script and suggest B-roll moments" :
                   captions?.length > 0 ? "AI will analyze the transcript and suggest B-roll moments" :
                   "AI will transcribe your video and suggest B-roll moments"}
                </div>
              </div>
              <button
                onClick={handleAnalyze}
                style={{
                  padding: "10px 20px",
                  background: C.amber,
                  border: "none",
                  borderRadius: 8,
                  color: "#000",
                  fontSize: 13,
                  fontWeight: 600,
                  cursor: "pointer",
                  display: "flex",
                  alignItems: "center",
                  gap: 8,
                  fontFamily: "inherit",
                  whiteSpace: "nowrap",
                }}
              >
                <Sparkles size={14} /> {scriptId ? "Analyze Script" : "Analyze Video"}
              </button>
            </div>
            {analysisError && (
              <div style={{ marginTop: 8, fontSize: 11, color: "#f87171" }}>{analysisError}</div>
            )}
          </div>
        )}

        {/* Analyzing state */}
        {analyzing && (
          <div style={{ textAlign: "center", padding: "32px 0" }}>
            <Loader2 size={24} color={C.amber} style={{ margin: "0 auto 12px", animation: "spin 1s linear infinite" }} />
            <div style={{ fontSize: 13, color: C.textMuted }}>
              {scriptId ? "Analyzing script for B-roll opportunities..." : "Transcribing & analyzing video for B-roll opportunities..."}
            </div>
          </div>
        )}

        {/* Suggestions */}
        {!analyzing && suggestions.length > 0 && (
          <>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
              <div style={{ fontSize: 11, color: C.textDim }}>
                Suggested B-Roll Moments (click to generate)
              </div>
              {/* Image / Video / Definition toggle */}
              <div style={{ display: "flex", gap: 4, background: "rgba(255,255,255,0.05)", borderRadius: 6, padding: 2 }}>
                <button
                  onClick={() => setBrollType("image")}
                  style={{
                    padding: "4px 10px",
                    background: brollType === "image" ? "rgba(245,158,11,0.3)" : "transparent",
                    border: "none",
                    borderRadius: 4,
                    color: brollType === "image" ? C.amber : C.textMuted,
                    fontSize: 10,
                    fontWeight: 600,
                    cursor: "pointer",
                    fontFamily: "inherit",
                  }}
                >
                  Image
                </button>
                <button
                  onClick={() => setBrollType("video")}
                  style={{
                    padding: "4px 10px",
                    background: brollType === "video" ? "rgba(45,212,191,0.3)" : "transparent",
                    border: "none",
                    borderRadius: 4,
                    color: brollType === "video" ? "#2dd4bf" : C.textMuted,
                    fontSize: 10,
                    fontWeight: 600,
                    cursor: "pointer",
                    fontFamily: "inherit",
                  }}
                >
                  Video
                </button>
                <button
                  onClick={() => setBrollType("definition")}
                  style={{
                    padding: "4px 10px",
                    background: brollType === "definition" ? "rgba(168,85,247,0.3)" : "transparent",
                    border: "none",
                    borderRadius: 4,
                    color: brollType === "definition" ? "#a78bfa" : C.textMuted,
                    fontSize: 10,
                    fontWeight: 600,
                    cursor: "pointer",
                    fontFamily: "inherit",
                  }}
                >
                  Definition
                </button>
              </div>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              {suggestions.map((suggestion, idx) => {
                const generated = generatedImages[idx];
                const isSelected = selectedSuggestion?.idx === idx;
                const isGenerating = generatingSet.has(idx);

                return (
                  <div
                    key={idx}
                    style={{
                      display: "flex",
                      gap: 12,
                      padding: 12,
                      background: isSelected ? "rgba(245,158,11,0.1)" : "rgba(255,255,255,0.03)",
                      border: isSelected ? "1px solid " + C.amber : "1px solid " + C.border,
                      borderRadius: 10,
                    }}
                  >
                    {/* Timestamp badge */}
                    <div style={{
                      flex: "0 0 auto",
                      display: "flex",
                      flexDirection: "column",
                      alignItems: "center",
                      gap: 4,
                    }}>
                      <div style={{
                        background: "rgba(245,158,11,0.2)",
                        color: C.amber,
                        padding: "4px 8px",
                        borderRadius: 6,
                        fontSize: 11,
                        fontWeight: 600,
                        fontFamily: "monospace",
                      }}>
                        {formatTime(suggestion.timestamp)}
                      </div>
                      <div style={{ fontSize: 9, color: C.textFaint }}>{suggestion.duration}s</div>
                    </div>

                    {/* Image preview or generate button */}
                    <div
                      style={{
                        flex: "0 0 auto",
                        width: 60,
                        height: 100,
                        borderRadius: 6,
                        overflow: "hidden",
                        background: generated ? "#111" : "rgba(245,158,11,0.1)",
                        border: generated ? "none" : "1px dashed " + C.amber,
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        cursor: "pointer",
                        position: "relative",
                      }}
                      onClick={() => {
                        if (generated) {
                          // Open preview modal
                          setPreviewItem({ ...generated, prompt: suggestion.prompt });
                        } else if (!isGenerating) {
                          handleGenerateForSuggestion(suggestion, idx);
                        }
                      }}
                    >
                      {generated ? (
                        <>
                          {generated.type === "video" || generated.url?.endsWith(".mp4") ? (
                            <video
                              src={`http://localhost:8000${generated.url}`}
                              style={{ width: "100%", height: "100%", objectFit: "cover" }}
                              muted
                              loop
                              autoPlay
                              playsInline
                            />
                          ) : (
                            <img
                              src={`http://localhost:8000${generated.url}`}
                              alt={suggestion.prompt}
                              style={{ width: "100%", height: "100%", objectFit: "cover" }}
                            />
                          )}
                          {/* Preview overlay on hover */}
                          <div style={{
                            position: "absolute",
                            top: 0, left: 0, right: 0, bottom: 0,
                            background: "rgba(0,0,0,0.5)",
                            display: "flex",
                            alignItems: "center",
                            justifyContent: "center",
                            opacity: 0,
                            transition: "opacity 0.2s",
                          }}
                          onMouseEnter={(e) => e.currentTarget.style.opacity = 1}
                          onMouseLeave={(e) => e.currentTarget.style.opacity = 0}
                          >
                            <Eye size={20} color="#fff" />
                          </div>
                        </>
                      ) : isGenerating ? (
                        <Loader2 size={16} color={C.amber} style={{ animation: "spin 1s linear infinite" }} />
                      ) : (
                        <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 4 }}>
                          <Sparkles size={16} color={C.amber} />
                          <span style={{ fontSize: 8, color: C.amber }}>Generate</span>
                        </div>
                      )}
                    </div>

                    {/* Description */}
                    <div style={{ flex: 1, minWidth: 0 }}>
                      {/* Skill dropdown */}
                      {(() => {
                        const currentSkill = suggestion.skill || detectSkill(suggestion.prompt);
                        const skillInfo = SKILL_TYPES[currentSkill] || SKILL_TYPES.lifestyle;
                        return (
                          <select
                            value={currentSkill}
                            onChange={(e) => updateSuggestionSkill(idx, e.target.value)}
                            style={{
                              padding: "3px 8px",
                              marginBottom: 6,
                              borderRadius: 4,
                              fontSize: 10,
                              fontWeight: 600,
                              textTransform: "uppercase",
                              background: skillInfo.bg,
                              color: skillInfo.color,
                              border: `1px solid ${skillInfo.color}40`,
                              cursor: "pointer",
                              fontFamily: "inherit",
                              outline: "none",
                            }}
                          >
                            {Object.entries(SKILL_TYPES).map(([key, val]) => (
                              <option key={key} value={key} style={{ background: "#1a1a1a", color: val.color }}>
                                {val.label}
                              </option>
                            ))}
                          </select>
                        );
                      })()}
                      <div style={{ fontSize: 12, color: C.text, marginBottom: 4, lineHeight: 1.4 }}>
                        {suggestion.prompt.length > 120 ? suggestion.prompt.slice(0, 120) + "..." : suggestion.prompt}
                      </div>
                      <div style={{ fontSize: 10, color: C.textFaint }}>{suggestion.reason}</div>
                    </div>

                    {/* Use button + saved indicator */}
                    {generated && (
                      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 4, alignSelf: "center" }}>
                        <button
                          onClick={() => setSelectedSuggestion({ ...suggestion, idx, image: generated })}
                          style={{
                            padding: "6px 12px",
                            background: isSelected ? C.amber : "rgba(255,255,255,0.05)",
                            border: "none",
                            borderRadius: 6,
                            color: isSelected ? "#000" : C.textMuted,
                            fontSize: 11,
                            cursor: "pointer",
                            fontFamily: "inherit",
                          }}
                        >
                          {isSelected ? "Selected" : "Select"}
                        </button>
                        <div style={{ display: "flex", alignItems: "center", gap: 3, fontSize: 9, color: C.green }}>
                          <Check size={10} /> Saved
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </>
        )}

        {/* Actions bar - show when we have suggestions */}
        {suggestions.length > 0 && (
          <div style={{ marginTop: 16, display: "flex", alignItems: "center", gap: 12 }}>
            <button
              onClick={() => { setSuggestions([]); setGeneratedImages({}); setSelectedSuggestion(null); }}
              style={{
                padding: "6px 12px",
                background: "transparent",
                border: "1px solid " + C.border,
                borderRadius: 6,
                color: C.textMuted,
                fontSize: 11,
                cursor: "pointer",
                fontFamily: "inherit",
                display: "flex",
                alignItems: "center",
                gap: 6,
              }}
            >
              <RefreshCw size={12} /> Re-analyze
            </button>
            <button
              onClick={() => { setShowLibrary(!showLibrary); if (!showLibrary) loadLibrary(); }}
              style={{
                padding: "6px 12px",
                background: showLibrary ? "rgba(168,85,247,0.2)" : "transparent",
                border: showLibrary ? "1px solid rgba(168,85,247,0.5)" : "1px solid " + C.border,
                borderRadius: 6,
                color: showLibrary ? "#a78bfa" : C.textMuted,
                fontSize: 11,
                cursor: "pointer",
                fontFamily: "inherit",
                display: "flex",
                alignItems: "center",
                gap: 6,
              }}
            >
              📚 Library {library.length > 0 && `(${library.length})`}
            </button>
            <div style={{ flex: 1 }} />
            <button
              onClick={() => setShowManual(!showManual)}
              style={{
                padding: "6px 12px",
                background: showManual ? "rgba(255,255,255,0.1)" : "transparent",
                border: "1px solid " + C.border,
                borderRadius: 6,
                color: C.textMuted,
                fontSize: 11,
                cursor: "pointer",
                fontFamily: "inherit",
              }}
            >
              {showManual ? "Hide Custom" : "+ Custom Prompt"}
            </button>
          </div>
        )}

        {/* B-Roll Library */}
        {showLibrary && (
          <div style={{ marginTop: 12, padding: 12, background: "rgba(168,85,247,0.05)", borderRadius: 8, border: "1px solid rgba(168,85,247,0.2)" }}>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: "#a78bfa" }}>B-Roll Library</div>
              <div style={{ fontSize: 10, color: C.textMuted }}>{library.length} items</div>
            </div>
            {loadingLibrary ? (
              <div style={{ textAlign: "center", padding: 20 }}>
                <Loader2 size={20} color="#a78bfa" style={{ animation: "spin 1s linear infinite" }} />
              </div>
            ) : library.length === 0 ? (
              <div style={{ textAlign: "center", padding: 20, color: C.textMuted, fontSize: 12 }}>
                No B-roll saved yet. Generate some to build your library!
              </div>
            ) : (
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(80px, 1fr))", gap: 8, maxHeight: 300, overflowY: "auto" }}>
                {library.map((item, idx) => (
                  <div
                    key={item.url || idx}
                    onClick={() => setPreviewItem(item)}
                    style={{
                      position: "relative",
                      aspectRatio: "9/16",
                      borderRadius: 6,
                      overflow: "hidden",
                      cursor: "pointer",
                      border: "2px solid transparent",
                      transition: "border-color 0.2s",
                    }}
                    onMouseEnter={(e) => e.currentTarget.style.borderColor = "#a78bfa"}
                    onMouseLeave={(e) => e.currentTarget.style.borderColor = "transparent"}
                  >
                    {item.type === "video" || item.url?.endsWith(".mp4") ? (
                      <video
                        src={`http://localhost:8000${item.url}`}
                        style={{ width: "100%", height: "100%", objectFit: "cover" }}
                        muted
                        loop
                        onMouseEnter={(e) => e.target.play()}
                        onMouseLeave={(e) => e.target.pause()}
                      />
                    ) : (
                      <img
                        src={`http://localhost:8000${item.url}`}
                        alt={item.prompt}
                        style={{ width: "100%", height: "100%", objectFit: "cover" }}
                      />
                    )}
                    {/* Type badge */}
                    <div style={{
                      position: "absolute",
                      top: 4,
                      right: 4,
                      padding: "2px 4px",
                      background: item.type === "video" ? "rgba(45,212,191,0.9)" : "rgba(245,158,11,0.9)",
                      borderRadius: 3,
                      fontSize: 8,
                      fontWeight: 600,
                      color: "#000",
                    }}>
                      {item.type === "video" ? "VID" : "IMG"}
                    </div>
                    {/* Preview overlay */}
                    <div style={{
                      position: "absolute",
                      top: 0, left: 0, right: 0, bottom: 0,
                      background: "rgba(0,0,0,0.6)",
                      display: "flex",
                      flexDirection: "column",
                      alignItems: "center",
                      justifyContent: "center",
                      gap: 4,
                      opacity: 0,
                      transition: "opacity 0.2s",
                    }}
                    onMouseEnter={(e) => e.currentTarget.style.opacity = 1}
                    onMouseLeave={(e) => e.currentTarget.style.opacity = 0}
                    >
                      <Eye size={16} color="#fff" />
                      <span style={{ fontSize: 8, color: "#fff" }}>Preview</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Info when nothing available */}
        {!canAnalyze && suggestions.length === 0 && !analyzing && (
          <div style={{ marginBottom: 12, padding: 12, background: "rgba(255,255,255,0.03)", borderRadius: 8 }}>
            <div style={{ fontSize: 12, color: C.textDim, marginBottom: 8 }}>
              No video loaded. Load a video to auto-generate B-roll suggestions.
            </div>
            <button
              onClick={() => setShowManual(true)}
              style={{
                padding: "6px 12px",
                background: "rgba(245,158,11,0.1)",
                border: "1px solid rgba(245,158,11,0.3)",
                borderRadius: 6,
                color: C.amber,
                fontSize: 11,
                cursor: "pointer",
                fontFamily: "inherit",
              }}
            >
              + Custom Prompt
            </button>
          </div>
        )}

        {/* Manual prompt input */}
        {showManual && (
          <div style={{ marginTop: 12 }}>
            <div style={{ fontSize: 10, color: C.textFaint, marginBottom: 6 }}>
              Tip: Use detailed prompts with lighting, camera angle, and mood for best results
            </div>
            <div style={{ display: "flex", gap: 8 }}>
            <input
              type="text"
              placeholder="e.g., 'Woman mid-30s stretching in bed, golden morning light, warm tones, 9:16 portrait'"
              value={manualPrompt}
              onChange={(e) => setManualPrompt(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && !generatingSet.has(-1) && handleGenerateManual()}
              style={{
                flex: 1,
                padding: "10px 14px",
                background: "rgba(255,255,255,0.05)",
                border: "1px solid " + C.border,
                borderRadius: 8,
                color: C.text,
                fontSize: 12,
                fontFamily: "inherit",
                outline: "none",
              }}
            />
            <button
              onClick={handleGenerateManual}
              disabled={generatingSet.has(-1) || !manualPrompt.trim()}
              style={{
                padding: "10px 16px",
                background: generatingSet.has(-1) || !manualPrompt.trim() ? "rgba(255,255,255,0.1)" : C.amber,
                border: "none",
                borderRadius: 8,
                color: generatingSet.has(-1) || !manualPrompt.trim() ? C.textDim : "#000",
                fontSize: 12,
                fontWeight: 600,
                cursor: generatingSet.has(-1) || !manualPrompt.trim() ? "default" : "pointer",
                display: "flex",
                alignItems: "center",
                gap: 6,
                fontFamily: "inherit",
              }}
            >
              {generatingSet.has(-1) ? <Loader2 size={12} style={{ animation: "spin 1s linear infinite" }} /> : <Sparkles size={12} />}
              Generate
            </button>
            </div>
          </div>
        )}

        {/* Apply to video controls */}
        {selectedSuggestion?.image && (
          <div style={{ marginTop: 16, padding: 16, background: "rgba(45,212,191,0.08)", borderRadius: 8, border: "1px solid rgba(45,212,191,0.3)" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 12 }}>
              <div style={{
                width: 50,
                height: 85,
                borderRadius: 6,
                overflow: "hidden",
                border: "2px solid " + C.amber,
              }}>
                <img
                  src={`http://localhost:8000${selectedSuggestion.image.url}`}
                  alt="Selected"
                  style={{ width: "100%", height: "100%", objectFit: "cover" }}
                />
              </div>
              <div style={{ flex: 1 }}>
                <div style={{ fontSize: 12, fontWeight: 600, color: C.text, marginBottom: 4 }}>Ready to insert</div>
                <div style={{ fontSize: 11, color: C.textMuted }}>
                  At {formatTime(selectedSuggestion.timestamp)} for {selectedSuggestion.duration}s
                </div>
              </div>
            </div>

            {/* B-roll Settings */}
            <div style={{ display: "flex", flexWrap: "wrap", gap: 16, marginBottom: 12, padding: "12px 0", borderTop: "1px solid rgba(255,255,255,0.1)" }}>
              {/* Size */}
              <div style={{ flex: "1 1 120px" }}>
                <div style={{ fontSize: 10, color: C.textFaint, marginBottom: 6, textTransform: "uppercase" }}>Size</div>
                <div style={{ display: "flex", gap: 4 }}>
                  {[25, 50, 75, 100].map((size) => (
                    <button
                      key={size}
                      onClick={() => setBrollSize(size)}
                      style={{
                        flex: 1,
                        padding: "6px 0",
                        background: brollSize === size ? "rgba(45,212,191,0.3)" : "rgba(255,255,255,0.05)",
                        border: brollSize === size ? "1px solid #2dd4bf" : "1px solid transparent",
                        borderRadius: 4,
                        color: brollSize === size ? "#2dd4bf" : C.textMuted,
                        fontSize: 10,
                        cursor: "pointer",
                        fontFamily: "inherit",
                      }}
                    >
                      {size}%
                    </button>
                  ))}
                </div>
              </div>

              {/* Position */}
              <div style={{ flex: "1 1 120px" }}>
                <div style={{ fontSize: 10, color: C.textFaint, marginBottom: 6, textTransform: "uppercase" }}>Position</div>
                <div style={{ display: "flex", gap: 4 }}>
                  {[["top", "Top"], ["center", "Mid"], ["bottom", "Bottom"]].map(([val, label]) => (
                    <button
                      key={val}
                      onClick={() => setBrollPosition(val)}
                      style={{
                        flex: 1,
                        padding: "6px 0",
                        background: brollPosition === val ? "rgba(45,212,191,0.3)" : "rgba(255,255,255,0.05)",
                        border: brollPosition === val ? "1px solid #2dd4bf" : "1px solid transparent",
                        borderRadius: 4,
                        color: brollPosition === val ? "#2dd4bf" : C.textMuted,
                        fontSize: 10,
                        cursor: "pointer",
                        fontFamily: "inherit",
                      }}
                    >
                      {label}
                    </button>
                  ))}
                </div>
              </div>

              {/* Animation */}
              <div style={{ flex: "1 1 180px" }}>
                <div style={{ fontSize: 10, color: C.textFaint, marginBottom: 6, textTransform: "uppercase" }}>Animation</div>
                <select
                  value={brollAnimate}
                  onChange={(e) => setBrollAnimate(e.target.value)}
                  style={{
                    width: "100%",
                    padding: "6px 8px",
                    background: "rgba(255,255,255,0.05)",
                    border: "1px solid rgba(255,255,255,0.1)",
                    borderRadius: 4,
                    color: C.text,
                    fontSize: 11,
                    cursor: "pointer",
                    fontFamily: "inherit",
                    outline: "none",
                  }}
                >
                  <option value="zoom_in">Zoom In (Ken Burns)</option>
                  <option value="zoom_out">Zoom Out</option>
                  <option value="pan_left">Pan Left</option>
                  <option value="pan_right">Pan Right</option>
                  <option value="none">No Animation</option>
                </select>
              </div>
            </div>

            <button
              onClick={handleApply}
              disabled={applying}
              style={{
                width: "100%",
                padding: "12px 20px",
                background: applying ? "rgba(255,255,255,0.1)" : "#2dd4bf",
                border: "none",
                borderRadius: 8,
                color: applying ? C.textDim : "#000",
                fontSize: 13,
                fontWeight: 600,
                cursor: applying ? "default" : "pointer",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                gap: 8,
                fontFamily: "inherit",
              }}
            >
              {applying ? <><Loader2 size={14} style={{ animation: "spin 1s linear infinite" }} /> Adding...</> : "Add to Video"}
            </button>
          </div>
        )}

        {/* B-roll video result */}
        {brollVideo && (
          <div style={{ marginTop: 16, padding: 16, background: "rgba(16,185,129,0.06)", borderRadius: 8, border: "1px solid " + C.greenBorder }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 12 }}>
              <Check size={14} color={C.green} />
              <span style={{ fontSize: 12, fontWeight: 600, color: C.green }}>B-Roll Added</span>
            </div>
            <video src={`http://localhost:8000${brollVideo.url}`} controls preload="metadata" style={{ width: "100%", maxHeight: 300, borderRadius: 8 }} />
            <a
              href={`http://localhost:8000${brollVideo.url}`}
              download={brollVideo.output}
              style={{ display: "inline-flex", alignItems: "center", gap: 6, marginTop: 12, fontSize: 12, color: C.amber, textDecoration: "none" }}
            >
              <Download size={12} /> Download with B-Roll
            </a>
          </div>
        )}

        <div style={{ marginTop: 12, fontSize: 10, color: C.textFaint }}>
          Tip: Generate images that match your script content for engaging B-roll cutaways
        </div>

        {/* Preview Modal */}
        {previewItem && (
          <div
            style={{
              position: "fixed",
              top: 0,
              left: 0,
              right: 0,
              bottom: 0,
              background: "rgba(0,0,0,0.9)",
              zIndex: 9999,
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              justifyContent: "center",
              padding: 20,
            }}
            onClick={() => setPreviewItem(null)}
          >
            {/* Close button */}
            <button
              onClick={() => setPreviewItem(null)}
              style={{
                position: "absolute",
                top: 20,
                right: 20,
                background: "rgba(255,255,255,0.1)",
                border: "none",
                borderRadius: 8,
                padding: "8px 16px",
                color: "#fff",
                fontSize: 13,
                cursor: "pointer",
                display: "flex",
                alignItems: "center",
                gap: 6,
                fontFamily: "inherit",
              }}
            >
              <X size={16} /> Close
            </button>

            {/* Video/Image preview */}
            <div
              onClick={(e) => e.stopPropagation()}
              style={{
                maxWidth: "90%",
                maxHeight: "80vh",
                borderRadius: 12,
                overflow: "hidden",
              }}
            >
              {previewItem.type === "video" || previewItem.url?.endsWith(".mp4") ? (
                <video
                  src={`http://localhost:8000${previewItem.url}`}
                  controls
                  autoPlay
                  loop
                  style={{ maxWidth: "100%", maxHeight: "70vh", borderRadius: 12 }}
                />
              ) : (
                <img
                  src={`http://localhost:8000${previewItem.url}`}
                  alt="Preview"
                  style={{ maxWidth: "100%", maxHeight: "70vh", borderRadius: 12 }}
                />
              )}
            </div>

            {/* Prompt text */}
            <div style={{
              marginTop: 16,
              padding: "12px 20px",
              background: "rgba(255,255,255,0.1)",
              borderRadius: 8,
              maxWidth: 600,
              textAlign: "center",
            }}>
              <div style={{ fontSize: 12, color: "rgba(255,255,255,0.6)", marginBottom: 4 }}>Prompt</div>
              <div style={{ fontSize: 13, color: "#fff", lineHeight: 1.5 }}>
                {previewItem.prompt || "Custom B-roll"}
              </div>
            </div>

            {/* Action buttons */}
            <div style={{ display: "flex", gap: 12, marginTop: 16 }}>
              {/* Saved indicator */}
              <div style={{
                padding: "12px 20px",
                background: "rgba(16,185,129,0.15)",
                border: "1px solid rgba(16,185,129,0.3)",
                borderRadius: 8,
                color: C.green,
                fontSize: 13,
                display: "flex",
                alignItems: "center",
                gap: 8,
              }}>
                <Check size={16} /> Saved to Library
              </div>

              {/* Use this button */}
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  // Select this item for use
                  const suggestion = { prompt: previewItem.prompt || "Custom B-roll", timestamp: 2, duration: 5, reason: "Selected from preview" };
                  setSelectedSuggestion({ ...suggestion, idx: 0, image: previewItem });
                  setPreviewItem(null);
                }}
                style={{
                  padding: "12px 24px",
                  background: C.amber,
                  border: "none",
                  borderRadius: 8,
                  color: "#000",
                  fontSize: 14,
                  fontWeight: 600,
                  cursor: "pointer",
                  fontFamily: "inherit",
                  display: "flex",
                  alignItems: "center",
                  gap: 8,
                }}
              >
                <Plus size={16} /> Use This B-Roll
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

function S6({ scriptId, stitchedVideo, trimmedVideo, captionedVideo, onCaptionComplete, onFinalVideo, finalVideo, onUploadVideo, uploadingVideo, scenes = [] }) {
  const [musicFile, setMusicFile] = useState(null);
  const [musicPath, setMusicPath] = useState(null);
  const [uploadingMusic, setUploadingMusic] = useState(false);
  const [applyingMusic, setApplyingMusic] = useState(false);
  const [musicVolume, setMusicVolume] = useState(0.2);
  const musicInputRef = useRef(null);
  const videoInputRef = useRef(null);

  // Logo state
  const [logos, setLogos] = useState([]);
  const [selectedLogo, setSelectedLogo] = useState(null);
  const [uploadingLogo, setUploadingLogo] = useState(false);
  const [applyingLogo, setApplyingLogo] = useState(false);
  const [logoPosition, setLogoPosition] = useState("top-right");
  const [logoSize, setLogoSize] = useState(80);
  const [logoVideo, setLogoVideo] = useState(null);
  const logoInputRef = useRef(null);

  // Text overlay state
  const [overlayText, setOverlayText] = useState("");
  const [overlayDuration, setOverlayDuration] = useState(3);
  const [overlayStyle, setOverlayStyle] = useState("tiktok");
  const [overlayPosition, setOverlayPosition] = useState(18); // % from top
  const [overlayScale, setOverlayScale] = useState(100); // % scale
  const [overlayWidth, setOverlayWidth] = useState(80); // % of video width
  const [overlayRadius, setOverlayRadius] = useState(8); // corner radius in pixels
  const [applyingText, setApplyingText] = useState(false);
  const [textVideo, setTextVideo] = useState(null);
  const [isDragging, setIsDragging] = useState(false);
  const overlayPreviewRef = useRef(null);

  // Load logos on mount
  useEffect(() => {
    api.listLogos().then(res => setLogos(res.logos || [])).catch(() => {});
  }, []);

  // Determine which video to show: final (with music) > captioned > trimmed > stitched
  const currentVideo = finalVideo
    ? `http://localhost:8000${finalVideo.url}`
    : captionedVideo
      ? `http://localhost:8000${captionedVideo.url}`
      : trimmedVideo
        ? `http://localhost:8000${trimmedVideo.url}`
        : stitchedVideo;

  // Extract filename from stitchedVideo URL (e.g., "http://localhost:8000/final/video.mp4" -> "video.mp4")
  const stitchedVideoFilename = stitchedVideo ? stitchedVideo.split('/').pop().split('?')[0] : "stitched.mp4";

  const currentVideoName = finalVideo
    ? finalVideo.output
    : captionedVideo
      ? captionedVideo.output
      : trimmedVideo
        ? trimmedVideo.output
        : stitchedVideoFilename;

  // Video to add music to (captioned > trimmed > stitched/uploaded)
  const videoForMusic = captionedVideo?.output || trimmedVideo?.output || stitchedVideoFilename;

  const handleMusicSelect = async (e) => {
    const file = e.target.files?.[0];
    if (file) {
      setUploadingMusic(true);
      try {
        const result = await api.uploadMusic(file);
        setMusicFile({ name: file.name });
        setMusicPath(result.path);
      } catch (err) {
        alert("Failed to upload music: " + err.message);
      }
      setUploadingMusic(false);
    }
    e.target.value = '';
  };

  const handleDrop = async (e) => {
    e.preventDefault();
    const file = e.dataTransfer.files?.[0];
    if (file && file.type.startsWith("audio/")) {
      setUploadingMusic(true);
      try {
        const result = await api.uploadMusic(file);
        setMusicFile({ name: file.name });
        setMusicPath(result.path);
      } catch (err) {
        alert("Failed to upload music: " + err.message);
      }
      setUploadingMusic(false);
    }
  };

  const handleApplyMusic = async () => {
    if (!musicPath) return;
    setApplyingMusic(true);
    try {
      const result = await api.addMusicToVideo({
        videoPath: videoForMusic,
        musicPath: musicPath,
        volume: musicVolume,
      });
      onFinalVideo?.(result);
    } catch (err) {
      alert("Failed to add music: " + err.message);
    }
    setApplyingMusic(false);
  };

  const handleLogoUpload = async (e) => {
    const file = e.target.files?.[0];
    if (file) {
      setUploadingLogo(true);
      try {
        const result = await api.uploadLogo(file);
        setLogos(prev => [...prev, result]);
        setSelectedLogo(result);
      } catch (err) {
        alert("Failed to upload logo: " + err.message);
      }
      setUploadingLogo(false);
    }
    e.target.value = '';
  };

  const handleApplyLogo = async () => {
    if (!selectedLogo) return;
    setApplyingLogo(true);
    try {
      // Use the best available video (with music > captioned > trimmed > stitched)
      const videoToUse = finalVideo?.output || captionedVideo?.output || trimmedVideo?.output || stitchedVideoFilename;
      const result = await api.addLogoToVideo({
        videoPath: videoToUse,
        logoPath: selectedLogo.path,
        position: logoPosition,
        size: logoSize,
        margin: 20,
      });
      setLogoVideo(result);
    } catch (err) {
      alert("Failed to add logo: " + err.message);
    }
    setApplyingLogo(false);
  };

  const handleApplyText = async () => {
    if (!overlayText.trim()) return;
    setApplyingText(true);
    try {
      const videoToUse = finalVideo?.output || captionedVideo?.output || trimmedVideo?.output || stitchedVideoFilename;
      const result = await api.addTextOverlay({
        videoPath: videoToUse,
        text: overlayText,
        duration: overlayDuration,
        style: overlayStyle,
        position: overlayPosition,
        scale: overlayScale,
        width: overlayWidth,
        radius: overlayRadius,
      });
      // Update main video with text overlay (integrates into main flow)
      onFinalVideo?.({ ...result, hasTextOverlay: true });
      setTextVideo(null); // Clear separate preview
    } catch (err) {
      const msg = err?.message || (typeof err === 'string' ? err : JSON.stringify(err));
      alert("Failed to add text: " + msg);
      console.error("Text overlay error:", err);
    }
    setApplyingText(false);
  };

  const handleVideoUpload = async (e) => {
    const file = e.target.files?.[0];
    if (file && onUploadVideo) {
      onUploadVideo(file);
    }
    e.target.value = '';
  };

  const handleVideoDrop = (e) => {
    e.preventDefault();
    const file = e.dataTransfer.files?.[0];
    if (file && file.type.startsWith("video/") && onUploadVideo) {
      onUploadVideo(file);
    }
  };

  if (!stitchedVideo && !trimmedVideo) {
    return (
      <div style={{ textAlign: "center", padding: "60px 0" }}>
        <input
          ref={videoInputRef}
          type="file"
          accept="video/*"
          onChange={handleVideoUpload}
          style={{ display: "none" }}
        />
        <div
          onClick={() => videoInputRef.current?.click()}
          onDragOver={(e) => e.preventDefault()}
          onDrop={handleVideoDrop}
          style={{
            width: 200, height: 140, borderRadius: 16, background: "rgba(255,255,255,0.03)",
            border: "2px dashed " + C.border, display: "flex", flexDirection: "column",
            alignItems: "center", justifyContent: "center", margin: "0 auto 16px", cursor: "pointer",
            transition: "all 0.2s"
          }}
          onMouseOver={(e) => { e.currentTarget.style.borderColor = C.amber; e.currentTarget.style.background = "rgba(251,191,36,0.05)"; }}
          onMouseOut={(e) => { e.currentTarget.style.borderColor = C.border; e.currentTarget.style.background = "rgba(255,255,255,0.03)"; }}
        >
          {uploadingVideo ? (
            <Loader2 size={24} color={C.amber} style={{ animation: "spin 1s linear infinite" }} />
          ) : (
            <Upload size={24} color="rgba(255,255,255,0.4)" />
          )}
          <p style={{ fontSize: 12, color: C.textDim, margin: "12px 0 0 0" }}>
            {uploadingVideo ? "Uploading..." : "Upload a video"}
          </p>
        </div>
        <p style={{ fontSize: 14, color: C.textMuted, margin: 0 }}>No video to finalize</p>
        <p style={{ fontSize: 12, color: C.textDim, marginTop: 8 }}>Upload a video or go back to Step 4 to stitch clips</p>
      </div>
    );
  }

  return (
    <div>
      {/* Video Preview */}
      <div style={{ marginBottom: 32 }}>
        <Label>Video Preview</Label>
        <div style={{ display: "flex", justifyContent: "center" }}>
          <video src={currentVideo} controls style={{ maxHeight: 400, borderRadius: 12, background: "#000" }} />
        </div>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 12, marginTop: 12, flexWrap: "wrap" }}>
          {captionedVideo && (
            <>
              <Check size={14} color={C.green} />
              <span style={{ fontSize: 12, color: C.green }}>Captions ({captionedVideo.style})</span>
            </>
          )}
          {finalVideo && (
            <>
              <Check size={14} color={C.green} />
              <span style={{ fontSize: 12, color: C.green }}>Music added</span>
            </>
          )}
          {captionedVideo && !finalVideo && (
            <button onClick={() => onCaptionComplete(null)} style={{ padding: "4px 10px", background: "rgba(255,255,255,0.1)", border: "1px solid " + C.border, borderRadius: 4, color: C.textMuted, fontSize: 11, cursor: "pointer", fontFamily: "inherit" }}>
              Redo Captions
            </button>
          )}
        </div>
        <div style={{ display: "flex", justifyContent: "center", marginTop: 12 }}>
          <a href={currentVideo} download={currentVideoName} style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 12, color: C.amber, textDecoration: "none" }}>
            <Download size={12} /> Download Video
          </a>
        </div>
      </div>

      {/* Captions Editor - show if no captions yet */}
      {!captionedVideo && (
        <CaptionsEditor
          videoUrl={currentVideo}
          videoName={trimmedVideo ? trimmedVideo.output : stitchedVideoFilename}
          onCaptionComplete={onCaptionComplete}
          scenes={scenes}
        />
      )}

      {/* Text Overlay - TikTok style with draggable preview */}
      {(captionedVideo || trimmedVideo || stitchedVideo) && (
        <div style={{ marginTop: 32 }}>
          <Label>Hook Text Overlay (First {overlayDuration}s)</Label>
          <div style={{ padding: 20, borderRadius: 12, border: "1px solid " + C.border, background: C.card }}>
            {/* Text input */}
            <textarea
              placeholder={"Sleeping 5 hours isn't discipline\nIt's why you look like sh*t"}
              value={overlayText}
              onChange={(e) => setOverlayText(e.target.value)}
              rows={2}
              style={{
                width: "100%",
                padding: "12px 16px",
                background: "rgba(255,255,255,0.05)",
                border: "1px solid " + C.border,
                borderRadius: 8,
                color: C.text,
                fontSize: 14,
                fontFamily: "inherit",
                outline: "none",
                resize: "vertical",
                lineHeight: 1.4,
              }}
            />

            {/* Draggable Preview */}
            {overlayText.trim() && (
              <div
                ref={overlayPreviewRef}
                style={{
                  marginTop: 16,
                  position: "relative",
                  width: "100%",
                  maxWidth: 300,
                  aspectRatio: "9/16",
                  background: "#000",
                  borderRadius: 12,
                  overflow: "hidden",
                  margin: "16px auto",
                  cursor: "default",
                }}
              >
                {/* Video thumbnail */}
                <video
                  src={currentVideo}
                  style={{ width: "100%", height: "100%", objectFit: "cover", pointerEvents: "none" }}
                  muted
                />
                {/* Draggable & Resizable text overlay */}
                <div
                  style={{
                    position: "absolute",
                    left: "50%",
                    top: `${overlayPosition}%`,
                    transform: "translateX(-50%)",
                    width: `${overlayWidth}%`,
                    display: "flex",
                    flexDirection: "column",
                    alignItems: "center",
                  }}
                >
                  {/* Selection border with resize handles */}
                  <div
                    style={{
                      position: "relative",
                      width: "100%",
                      border: "2px dashed rgba(255,255,255,0.8)",
                      borderRadius: 12,
                      padding: 4,
                    }}
                  >
                    {/* The text box */}
                    <div
                      style={{
                        width: "100%",
                        background: overlayStyle === "tiktok" ? "white" : overlayStyle === "bold" ? "rgba(0,0,0,0.85)" : "transparent",
                        color: overlayStyle === "tiktok" ? "black" : "white",
                        padding: `${6 * overlayScale / 100}px ${12 * overlayScale / 100}px`,
                        borderRadius: overlayRadius * overlayScale / 100,
                        fontFamily: "Arial Rounded MT Bold, Arial Black, sans-serif",
                        fontSize: 12 * overlayScale / 100,
                        fontWeight: "bold",
                        textAlign: "center",
                        whiteSpace: "pre-wrap",
                        cursor: "grab",
                        userSelect: "none",
                        textShadow: overlayStyle === "minimal" ? "2px 2px 4px rgba(0,0,0,0.8)" : "none",
                        lineHeight: 1.3,
                        boxSizing: "border-box",
                      }}
                      draggable={false}
                      onMouseDown={(e) => {
                        e.preventDefault();
                        e.stopPropagation();
                        setIsDragging(true);
                        const container = overlayPreviewRef.current;
                        const rect = container.getBoundingClientRect();

                        const onMouseMove = (e) => {
                          const y = e.clientY - rect.top;
                          const percent = Math.max(5, Math.min(85, (y / rect.height) * 100));
                          setOverlayPosition(Math.round(percent));
                        };

                        const onMouseUp = () => {
                          setIsDragging(false);
                          window.removeEventListener("mousemove", onMouseMove);
                          window.removeEventListener("mouseup", onMouseUp);
                        };

                        window.addEventListener("mousemove", onMouseMove);
                        window.addEventListener("mouseup", onMouseUp);
                      }}
                    >
                      {overlayText}
                    </div>

                    {/* Left stretch handle */}
                    <div
                      style={{
                        position: "absolute",
                        left: -8,
                        top: "50%",
                        transform: "translateY(-50%)",
                        width: 8,
                        height: 32,
                        background: "white",
                        border: "2px solid #333",
                        borderRadius: 4,
                        cursor: "ew-resize",
                      }}
                      onMouseDown={(e) => {
                        e.preventDefault();
                        e.stopPropagation();
                        const container = overlayPreviewRef.current;
                        const rect = container.getBoundingClientRect();
                        const startX = e.clientX;
                        const startWidth = overlayWidth;

                        const onMouseMove = (e) => {
                          const deltaX = startX - e.clientX;
                          const deltaPercent = (deltaX / rect.width) * 100 * 2;
                          const newWidth = Math.max(30, Math.min(95, startWidth + deltaPercent));
                          setOverlayWidth(Math.round(newWidth));
                        };

                        const onMouseUp = () => {
                          window.removeEventListener("mousemove", onMouseMove);
                          window.removeEventListener("mouseup", onMouseUp);
                        };

                        window.addEventListener("mousemove", onMouseMove);
                        window.addEventListener("mouseup", onMouseUp);
                      }}
                    />

                    {/* Right stretch handle */}
                    <div
                      style={{
                        position: "absolute",
                        right: -8,
                        top: "50%",
                        transform: "translateY(-50%)",
                        width: 8,
                        height: 32,
                        background: "white",
                        border: "2px solid #333",
                        borderRadius: 4,
                        cursor: "ew-resize",
                      }}
                      onMouseDown={(e) => {
                        e.preventDefault();
                        e.stopPropagation();
                        const container = overlayPreviewRef.current;
                        const rect = container.getBoundingClientRect();
                        const startX = e.clientX;
                        const startWidth = overlayWidth;

                        const onMouseMove = (e) => {
                          const deltaX = e.clientX - startX;
                          const deltaPercent = (deltaX / rect.width) * 100 * 2;
                          const newWidth = Math.max(30, Math.min(95, startWidth + deltaPercent));
                          setOverlayWidth(Math.round(newWidth));
                        };

                        const onMouseUp = () => {
                          window.removeEventListener("mousemove", onMouseMove);
                          window.removeEventListener("mouseup", onMouseUp);
                        };

                        window.addEventListener("mousemove", onMouseMove);
                        window.addEventListener("mouseup", onMouseUp);
                      }}
                    />
                  </div>
                </div>

                {/* Hint */}
                <div style={{
                  position: "absolute",
                  bottom: 8,
                  left: "50%",
                  transform: "translateX(-50%)",
                  fontSize: 9,
                  color: "rgba(255,255,255,0.6)",
                  background: "rgba(0,0,0,0.5)",
                  padding: "4px 8px",
                  borderRadius: 4,
                }}>
                  Drag to move • Sides to stretch
                </div>
              </div>
            )}

            {/* Controls */}
            <div style={{ marginTop: 16, display: "flex", gap: 16, alignItems: "center", flexWrap: "wrap" }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <span style={{ fontSize: 11, color: C.textDim }}>Duration:</span>
                <input
                  type="range"
                  min="2"
                  max="6"
                  step="0.5"
                  value={overlayDuration}
                  onChange={(e) => setOverlayDuration(parseFloat(e.target.value))}
                  style={{ width: 60, accentColor: C.amber }}
                />
                <span style={{ fontSize: 11, color: C.textMuted, fontFamily: "monospace" }}>{overlayDuration}s</span>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <span style={{ fontSize: 11, color: C.textDim }}>Size:</span>
                <input
                  type="range"
                  min="50"
                  max="200"
                  step="5"
                  value={overlayScale}
                  onChange={(e) => setOverlayScale(parseInt(e.target.value))}
                  style={{ width: 60, accentColor: C.amber }}
                />
                <span style={{ fontSize: 11, color: C.textMuted, fontFamily: "monospace" }}>{overlayScale}%</span>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <span style={{ fontSize: 11, color: C.textDim }}>Corners:</span>
                <input
                  type="range"
                  min="0"
                  max="30"
                  step="2"
                  value={overlayRadius}
                  onChange={(e) => setOverlayRadius(parseInt(e.target.value))}
                  style={{ width: 50, accentColor: C.amber }}
                />
                <span style={{ fontSize: 11, color: C.textMuted, fontFamily: "monospace" }}>{overlayRadius}px</span>
              </div>
              <div style={{ display: "flex", gap: 6 }}>
                {["tiktok", "bold", "minimal"].map((s) => (
                  <button
                    key={s}
                    onClick={() => setOverlayStyle(s)}
                    style={{
                      padding: "4px 10px",
                      background: overlayStyle === s ? C.amber : "rgba(255,255,255,0.05)",
                      border: "1px solid " + (overlayStyle === s ? C.amber : C.border),
                      borderRadius: 6,
                      color: overlayStyle === s ? "#000" : C.textMuted,
                      fontSize: 11,
                      cursor: "pointer",
                      fontFamily: "inherit",
                      textTransform: "capitalize",
                    }}
                  >
                    {s === "tiktok" ? "TikTok" : s}
                  </button>
                ))}
              </div>
              <button
                onClick={handleApplyText}
                disabled={applyingText || !overlayText.trim()}
                style={{
                  marginLeft: "auto",
                  padding: "8px 16px",
                  background: applyingText || !overlayText.trim() ? "rgba(255,255,255,0.1)" : C.amber,
                  border: "none",
                  borderRadius: 8,
                  color: applyingText || !overlayText.trim() ? C.textDim : "#000",
                  fontSize: 12,
                  fontWeight: 600,
                  cursor: applyingText || !overlayText.trim() ? "default" : "pointer",
                  display: "flex",
                  alignItems: "center",
                  gap: 6,
                  fontFamily: "inherit",
                }}
              >
                {applyingText ? <><Loader2 size={12} style={{ animation: "spin 1s linear infinite" }} /> Adding...</> : "Add Text"}
              </button>
            </div>
            {finalVideo?.hasTextOverlay && (
              <div style={{ marginTop: 12, display: "flex", alignItems: "center", gap: 6 }}>
                <Check size={14} color={C.green} />
                <span style={{ fontSize: 12, color: C.green }}>Text overlay added to main video</span>
              </div>
            )}
          </div>
        </div>
      )}

      {/* AI B-Roll Generator */}
      {(captionedVideo || trimmedVideo || stitchedVideo) && (
        <BRollGenerator
          currentVideo={currentVideo}
          currentVideoName={currentVideoName}
          scriptId={scriptId}
        />
      )}

      {/* Background Music - show after captions or if skipping captions */}
      {(captionedVideo || trimmedVideo || stitchedVideo) && !finalVideo && (
        <div style={{ marginTop: 32 }}>
          <Label>Background Music (Optional)</Label>
          <input type="file" accept="audio/*" style={{ display: "none" }} ref={musicInputRef} onChange={handleMusicSelect} />
          <div
            onClick={() => !musicPath && musicInputRef.current?.click()}
            onDrop={handleDrop}
            onDragOver={(e) => e.preventDefault()}
            style={{ padding: 24, borderRadius: 12, border: "1px dashed " + (musicFile ? C.greenBorder : C.border), background: musicFile ? C.greenBg : C.card, textAlign: "center", cursor: musicPath ? "default" : "pointer" }}
          >
            {uploadingMusic ? (
              <Loader2 size={20} color={C.textDim} style={{ margin: "0 auto", animation: "spin 1s linear infinite" }} />
            ) : musicFile ? (
              <>
                <Check size={20} color={C.green} style={{ margin: "0 auto 8px" }} />
                <div style={{ fontSize: 13, color: C.green }}>{musicFile.name}</div>
                <div style={{ marginTop: 12, display: "flex", alignItems: "center", justifyContent: "center", gap: 12 }}>
                  <span style={{ fontSize: 11, color: C.textDim }}>Volume:</span>
                  <input type="range" min="0.05" max="0.5" step="0.05" value={musicVolume} onChange={(e) => setMusicVolume(parseFloat(e.target.value))} style={{ width: 100 }} />
                  <span style={{ fontSize: 11, color: C.textMuted }}>{Math.round(musicVolume * 100)}%</span>
                </div>
                <button onClick={handleApplyMusic} disabled={applyingMusic} style={{
                  marginTop: 16, padding: "10px 24px",
                  background: applyingMusic ? "rgba(255,255,255,0.1)" : "#2dd4bf",
                  border: "none", borderRadius: 8, color: applyingMusic ? C.textDim : "#000",
                  fontSize: 13, fontWeight: 600, cursor: applyingMusic ? "default" : "pointer",
                  display: "inline-flex", alignItems: "center", gap: 8, fontFamily: "inherit",
                }}>
                  {applyingMusic ? <><Loader2 size={14} style={{ animation: "spin 1s linear infinite" }} /> Adding music...</> : <><Music size={14} /> Add Music to Video</>}
                </button>
              </>
            ) : (
              <>
                <Upload size={20} color={C.textDim} style={{ margin: "0 auto 8px" }} />
                <div style={{ fontSize: 13, color: C.textDim }}>Drop audio file or click to upload</div>
              </>
            )}
          </div>
        </div>
      )}

      {/* Logo Overlay Section */}
      {(stitchedVideo || trimmedVideo || captionedVideo || finalVideo) && (
        <div style={{ marginTop: 32 }}>
          <Label>Podcast Logo</Label>
          <input
            ref={logoInputRef}
            type="file"
            accept="image/*"
            onChange={handleLogoUpload}
            style={{ display: "none" }}
          />

          <div style={{ display: "flex", gap: 16, flexWrap: "wrap" }}>
            {/* Logo Gallery */}
            <div style={{ flex: 1, minWidth: 200 }}>
              <div style={{ fontSize: 11, color: C.textDim, marginBottom: 8 }}>Select or upload a logo</div>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
                {logos.map((logo, i) => (
                  <div
                    key={i}
                    onClick={() => setSelectedLogo(logo)}
                    style={{
                      width: 60, height: 60, borderRadius: 8,
                      border: selectedLogo?.path === logo.path ? "2px solid " + C.amber : "1px solid " + C.border,
                      background: "rgba(255,255,255,0.03)", cursor: "pointer",
                      display: "flex", alignItems: "center", justifyContent: "center", overflow: "hidden",
                    }}
                  >
                    <img src={`http://localhost:8000${logo.url}`} alt={logo.name} style={{ maxWidth: "90%", maxHeight: "90%", objectFit: "contain" }} />
                  </div>
                ))}
                <div
                  onClick={() => logoInputRef.current?.click()}
                  style={{
                    width: 60, height: 60, borderRadius: 8,
                    border: "2px dashed " + C.border, background: "rgba(255,255,255,0.02)",
                    cursor: "pointer", display: "flex", alignItems: "center", justifyContent: "center",
                  }}
                >
                  {uploadingLogo ? <Loader2 size={16} color={C.textDim} style={{ animation: "spin 1s linear infinite" }} /> : <Plus size={20} color={C.textDim} />}
                </div>
              </div>
            </div>

            {/* Logo Settings */}
            {selectedLogo && (
              <div style={{ flex: 1, minWidth: 200 }}>
                <div style={{ marginBottom: 12 }}>
                  <div style={{ fontSize: 11, color: C.textDim, marginBottom: 6 }}>Position</div>
                  <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                    {["top-left", "top-right", "bottom-left", "bottom-right"].map(pos => (
                      <button
                        key={pos}
                        onClick={() => setLogoPosition(pos)}
                        style={{
                          padding: "6px 10px", borderRadius: 6, fontSize: 10,
                          background: logoPosition === pos ? C.amber : "rgba(255,255,255,0.05)",
                          color: logoPosition === pos ? "#000" : C.textDim,
                          border: "none", cursor: "pointer", fontFamily: "inherit",
                        }}
                      >
                        {pos.replace("-", " ")}
                      </button>
                    ))}
                  </div>
                </div>

                <div style={{ marginBottom: 12 }}>
                  <div style={{ fontSize: 11, color: C.textDim, marginBottom: 6 }}>Size: {logoSize}px</div>
                  <input
                    type="range" min="40" max="200" value={logoSize}
                    onChange={(e) => setLogoSize(parseInt(e.target.value))}
                    style={{ width: "100%", accentColor: C.amber }}
                  />
                </div>

                <button
                  onClick={handleApplyLogo}
                  disabled={applyingLogo}
                  style={{
                    padding: "10px 24px",
                    background: applyingLogo ? "rgba(255,255,255,0.1)" : C.amber,
                    border: "none", borderRadius: 8, color: applyingLogo ? C.textDim : "#000",
                    fontSize: 13, fontWeight: 600, cursor: applyingLogo ? "default" : "pointer",
                    display: "inline-flex", alignItems: "center", gap: 8, fontFamily: "inherit",
                  }}
                >
                  {applyingLogo ? <><Loader2 size={14} style={{ animation: "spin 1s linear infinite" }} /> Adding logo...</> : "Apply Logo"}
                </button>
              </div>
            )}
          </div>

          {/* Logo Video Result */}
          {logoVideo && (
            <div style={{ marginTop: 16, padding: 16, background: "rgba(16,185,129,0.06)", borderRadius: 12, border: "1px solid " + C.greenBorder }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 12 }}>
                <Check size={14} color={C.green} />
                <span style={{ fontSize: 12, fontWeight: 600, color: C.green }}>Logo Added</span>
              </div>
              <video src={`http://localhost:8000${logoVideo.url}`} controls preload="metadata" style={{ width: "100%", maxHeight: 300, borderRadius: 8 }} />
              <a
                href={`http://localhost:8000${logoVideo.url}`}
                download={logoVideo.output}
                style={{ display: "inline-flex", alignItems: "center", gap: 6, marginTop: 12, fontSize: 12, color: C.amber, textDecoration: "none" }}
              >
                <Download size={12} /> Download with Logo
              </a>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

// ─── MAIN ───

export default function App() {
  // Load persisted state from localStorage
  const getStoredValue = (key, defaultValue) => {
    try {
      const stored = localStorage.getItem(`mtrx_${key}`);
      return stored ? JSON.parse(stored) : defaultValue;
    } catch { return defaultValue; }
  };

  // Download file without navigating away
  const downloadFile = async (url, filename) => {
    try {
      // Use the download API endpoint which has proper CORS headers
      const downloadUrl = `http://localhost:8000/api/download?path=${encodeURIComponent(url)}&filename=${encodeURIComponent(filename)}`;
      const response = await fetch(downloadUrl);
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const blob = await response.blob();
      const blobUrl = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = blobUrl;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(blobUrl);
    } catch (err) {
      console.error('Download failed:', err);
      alert('Download failed: ' + err.message);
    }
  };

  // Download multiple files
  const downloadAllVideos = async (videos) => {
    for (const vid of videos) {
      await downloadFile(vid.url, vid.name || `video_${videos.indexOf(vid)}.mp4`);
      // Small delay between downloads to avoid browser blocking
      await new Promise(r => setTimeout(r, 300));
    }
  };

  const [step, setStep] = useState(() => getStoredValue("step", 0));
  const [brand, setBrand] = useState(() => getStoredValue("brand", ""));
  const [format, setFormat] = useState(() => getStoredValue("format", "solo_authority"));
  const [awareness, setAwareness] = useState(() => getStoredValue("awareness", "problem_aware"));
  const [avatar, setAvatar] = useState(() => getStoredValue("avatar", null));  // Guest avatar (or solo)
  const [hostAvatar, setHostAvatar] = useState(() => getStoredValue("hostAvatar", null));  // Host avatar for podcasts
  const [scenes, setScenes] = useState(() => getStoredValue("scenes", []));
  const [scriptId, setScriptId] = useState(() => getStoredValue("scriptId", null));
  const [creators, setCreators] = useState(() => getStoredValue("creators", []));
  const [voice, setVoice] = useState("rachel");
  const [pixarScenes, setPixarScenes] = useState(() => getStoredValue("pixarScenes", []));  // Parsed Pixar script scenes
  const [pixarScriptId, setPixarScriptId] = useState(() => getStoredValue("pixarScriptId", null));

  // Movie animation state
  const [movieJobId, setMovieJobId] = useState(() => getStoredValue("movieJobId", null));
  const [movieScenes, setMovieScenes] = useState(() => getStoredValue("movieScenes", []));
  const [movieImages, setMovieImages] = useState([]);
  const [movieVideos, setMovieVideos] = useState([]);
  const [movieStatus, setMovieStatus] = useState(null);
  const [movieGenerating, setMovieGenerating] = useState(new Set());
  const [movieQuestions, setMovieQuestions] = useState([]);
  const [movieAnswers, setMovieAnswers] = useState({});
  const [movieTestStart, setMovieTestStart] = useState(0); // Starting index for test batch
  const [movieStitchedUrl, setMovieStitchedUrl] = useState(null); // Final stitched video URL
  const [movieCharacters, setMovieCharacters] = useState([]);
  const [movieTitle, setMovieTitle] = useState("");
  const [movieUploading, setMovieUploading] = useState(false);
  const [movieCharacterRefs, setMovieCharacterRefs] = useState({}); // {characterName: {image: url, approved: bool}}
  const [movieSequentialMode, setMovieSequentialMode] = useState(true); // Sequential mode for better consistency
  const [movieCrossfade, setMovieCrossfade] = useState(true); // Crossfade transitions when stitching
  const [movieUpscaledUrl, setMovieUpscaledUrl] = useState(null); // Upscaled video URL

  // Podcast state (reuses movie infrastructure but with hook support)
  const [podcastHooks, setPodcastHooks] = useState([]); // UGC hook variants
  const [podcastUgcAvatar, setPodcastUgcAvatar] = useState(null); // Avatar for UGC hooks
  const [podcastExpertAvatar, setPodcastExpertAvatar] = useState(null); // Avatar for expert/main content

  // Persist key state to localStorage
  useEffect(() => {
    localStorage.setItem("mtrx_step", JSON.stringify(step));
    localStorage.setItem("mtrx_brand", JSON.stringify(brand));
    localStorage.setItem("mtrx_format", JSON.stringify(format));
    localStorage.setItem("mtrx_awareness", JSON.stringify(awareness));
    localStorage.setItem("mtrx_avatar", JSON.stringify(avatar));
    localStorage.setItem("mtrx_hostAvatar", JSON.stringify(hostAvatar));
    localStorage.setItem("mtrx_scenes", JSON.stringify(scenes));
    localStorage.setItem("mtrx_scriptId", JSON.stringify(scriptId));
    localStorage.setItem("mtrx_creators", JSON.stringify(creators));
    localStorage.setItem("mtrx_pixarScenes", JSON.stringify(pixarScenes));
    localStorage.setItem("mtrx_pixarScriptId", JSON.stringify(pixarScriptId));
    localStorage.setItem("mtrx_movieJobId", JSON.stringify(movieJobId));
    localStorage.setItem("mtrx_movieScenes", JSON.stringify(movieScenes));
  }, [step, brand, format, awareness, avatar, hostAvatar, scenes, scriptId, creators, pixarScenes, pixarScriptId, movieJobId, movieScenes]);

  // Reload movie job data on mount if we have a saved job ID
  useEffect(() => {
    const loadMovieJobData = async () => {
      if (!movieJobId) return;
      try {
        console.log("Reloading movie job data:", movieJobId);
        const status = await api.getMovieStatus(movieJobId);
        if (status?.script_data) {
          setMovieScenes(status.script_data.scenes || []);
          setMovieCharacters(status.script_data.characters || []);
          setMovieTitle(status.script_data.title || "");
          setMovieQuestions(status.script_data.questions || []);
        }
        // Also load character references
        const refsData = await api.getCharacterReferences(movieJobId);
        if (refsData?.character_references) {
          const refs = {};
          for (const [name, urls] of Object.entries(refsData.character_references)) {
            refs[name] = { urls, approved: true };
          }
          setMovieCharacterRefs(refs);
        }
        // Load images
        const imgData = await api.listMovieImages(movieJobId);
        setMovieImages(imgData?.images || []);
      } catch (err) {
        console.error("Failed to reload movie job:", err);
      }
    };
    loadMovieJobData();
  }, []); // Only on mount

  // Data from API
  const [brands, setBrands] = useState([]);
  const [avatars, setAvatars] = useState([]);
  const [preapprovedAvatars, setPreapprovedAvatars] = useState([]);
  const [clips, setClips] = useState([]);
  const [voices, setVoices] = useState([]);
  const [expandedClips, setExpandedClips] = useState([]);  // Clips preview (with splits)

  // Loading states
  const [loadingBrands, setLoadingBrands] = useState(true);
  const [loadingAvatars, setLoadingAvatars] = useState(false);
  const [loadingClips, setLoadingClips] = useState(false);
  const [generatingAvatar, setGeneratingAvatar] = useState(false);
  const [uploadingAvatar, setUploadingAvatar] = useState(false);
  const [generatingClips, setGeneratingClips] = useState(false);
  const [generatingScenes, setGeneratingScenes] = useState([]);
  const [generatingVoice, setGeneratingVoice] = useState(false);
  const [stitching, setStitching] = useState(false);
  const [stitchingClips, setStitchingClips] = useState(false);
  const [stitchProgress, setStitchProgress] = useState(0);
  const [stitchedVideo, setStitchedVideo] = useState(null);
  const [trimmedVideo, setTrimmedVideo] = useState(null);
  const [captionedVideo, setCaptionedVideo] = useState(null);
  const [finalVideo, setFinalVideo] = useState(null);
  const [convertingVoice, setConvertingVoice] = useState(false);
  const [voiceConvertedVideo, setVoiceConvertedVideo] = useState(null);
  const [speedingUp, setSpeedingUp] = useState(false);
  const [speedUpVideo, setSpeedUpVideo] = useState(null);
  const [uploadingVideo, setUploadingVideo] = useState(false);

  const [apiStatus, setApiStatus] = useState(null);
  const [showAddBrandModal, setShowAddBrandModal] = useState(false);
  const [addingBrand, setAddingBrand] = useState(false);
  const [musicFile, setMusicFile] = useState(null);
  const [uploadingMusic, setUploadingMusic] = useState(false);
  const [generatingVariation, setGeneratingVariation] = useState(false);

  // Animated pipeline mode
  const [mode, setMode] = useState(() => getStoredValue("mode", "notion")); // Default to Notion Queue
  const [animatedPipelineId, setAnimatedPipelineId] = useState(null);
  const [animatedStatus, setAnimatedStatus] = useState(null);
  const [animatedPolling, setAnimatedPolling] = useState(false);

  // Step-by-step animated pipeline
  const [heygenJobId, setHeygenJobId] = useState(null);
  const [heygenStatus, setHeygenStatus] = useState(null);
  const [heygenPolling, setHeygenPolling] = useState(false);
  const [selectedVoice, setSelectedVoice] = useState("pFZP5JQG7iQjIQuC4Bku"); // ElevenLabs Laura default
  const [videoProvider, setVideoProvider] = useState("replicate"); // "heygen" or "replicate"
  const [replicateModel, setReplicateModel] = useState("wav2lip"); // "sadtalker", "liveportrait", or "wav2lip"

  // B-roll generation
  const [brollJobId, setBrollJobId] = useState(null);
  const [brollStatus, setBrollStatus] = useState(null);
  const [brollPolling, setBrollPolling] = useState(false);

  // Composite generation
  const [compositeJobId, setCompositeJobId] = useState(null);
  const [compositeStatus, setCompositeStatus] = useState(null);
  const [compositePolling, setCompositePolling] = useState(false);

  // Stage VSL pipeline
  const [stageJobId, setStageJobId] = useState(null);
  const [stageStatus, setStageStatus] = useState(null);
  const [stagePolling, setStagePolling] = useState(false);
  const [stageCameraAngles, setStageCameraAngles] = useState(["wide", "medium", "close"]);
  const [stageExpandedClips, setStageExpandedClips] = useState([]);  // Expanded clips for cost estimate
  const [savedStageVideos, setSavedStageVideos] = useState([]);  // Saved videos from backend
  const [stageGeneratingScenes, setStageGeneratingScenes] = useState([]);  // Track which scenes are generating
  const [stageGeneratedClips, setStageGeneratedClips] = useState([]);  // Track completed clips

  // Debug: log when stageGeneratingScenes changes
  useEffect(() => {
    console.log("[Stage VSL] stageGeneratingScenes changed:", stageGeneratingScenes);
  }, [stageGeneratingScenes]);
  const [allSavedVideos, setAllSavedVideos] = useState([]);  // ALL saved videos from all pipelines
  const [videoCounts, setVideoCounts] = useState({});  // Video counts by pipeline
  const [videoProjects, setVideoProjects] = useState([]);  // Videos grouped by project

  // Notion Queue
  const [notionQueue, setNotionQueue] = useState([]);
  const [notionLoading, setNotionLoading] = useState(false);
  const [notionError, setNotionError] = useState(null);
  const [selectedNotionItems, setSelectedNotionItems] = useState([]);
  const [notionBatchJobId, setNotionBatchJobId] = useState(null);
  const [notionBatchStatus, setNotionBatchStatus] = useState(null);
  const [notionConnected, setNotionConnected] = useState(null); // null = not tested, true/false = result
  const [configuredNotionItems, setConfiguredNotionItems] = useState(() => {
    // Load from localStorage on init
    try {
      const saved = localStorage.getItem("configuredNotionItems");
      return saved ? JSON.parse(saved) : {};
    } catch {
      return {};
    }
  }); // pageId → { mode, avatar, hostAvatar, scriptId, scenes, configured: true }
  const [currentNotionPageId, setCurrentNotionPageId] = useState(null); // Track which Notion item we're editing
  const [batchGenerating, setBatchGenerating] = useState(false);
  const [batchProgress, setBatchProgress] = useState({ current: 0, total: 0, results: [] });

  // Persist configured items to localStorage
  useEffect(() => {
    if (Object.keys(configuredNotionItems).length > 0) {
      localStorage.setItem("configuredNotionItems", JSON.stringify(configuredNotionItems));
    }
  }, [configuredNotionItems]);

  // Load Notion queue when entering notion mode
  useEffect(() => {
    if (mode === "notion") {
      loadNotionQueue();
    }
  }, [mode]);

  const testNotionConnection = async () => {
    try {
      const result = await api.testNotionConnection();
      setNotionConnected(result.success);
      if (!result.success) {
        setNotionError(result.error || "Connection failed");
      }
      return result;
    } catch (e) {
      setNotionConnected(false);
      setNotionError(e.message);
      return { success: false, error: e.message };
    }
  };

  const loadNotionQueue = async () => {
    setNotionLoading(true);
    setNotionError(null);
    try {
      // First test connection if not tested
      if (notionConnected === null) {
        const connResult = await testNotionConnection();
        if (!connResult.success) {
          setNotionLoading(false);
          return;
        }
      }

      const data = await api.getNotionQueue();
      setNotionQueue(data.items || []);
      console.log(`Loaded ${data.count} items from Notion queue`);
    } catch (e) {
      setNotionError(e.message);
      console.error("Failed to load Notion queue:", e);
    } finally {
      setNotionLoading(false);
    }
  };

  // Detect video type from naming convention
  // e.g., MTRX_SE_B1_AIDEB1 → "debate", MTRX_SE_B1_AISS1 → "stage", MTRX_SE_B1_AIPOD1 → "podcast"
  const detectVideoType = (title) => {
    if (!title) return { mode: "stage", label: "Stage VSL", code: "UNK" };
    const upper = title.toUpperCase();

    // Look for type codes in the title
    if (upper.includes("DEB")) return { mode: "debate", label: "Debate", code: "DEB", color: "#EF4444", bg: "rgba(239,68,68,0.15)" };
    if (upper.includes("SS")) return { mode: "stage", label: "Stage VSL", code: "SS", color: "#EC4899", bg: "rgba(236,72,153,0.15)" };
    if (upper.includes("POD")) return { mode: "debate", label: "Podcast", code: "POD", color: "#F59E0B", bg: "rgba(245,158,11,0.15)" }; // Use debate for now
    if (upper.includes("UGC")) return { mode: "stage", label: "UGC", code: "UGC", color: "#10B981", bg: "rgba(16,185,129,0.15)" }; // UGC → stage for solo content
    if (upper.includes("ANI")) return { mode: "animated", label: "Animated", code: "ANI", color: "#8B5CF6", bg: "rgba(139,92,246,0.15)" };

    // Default to stage
    return { mode: "stage", label: "Stage VSL", code: "UNK", color: "#EC4899", bg: "rgba(236,72,153,0.15)" };
  };

  // Load a Notion item into the regular workflow
  const loadNotionItemIntoWorkflow = (item, targetMode = "stage") => {
    console.log("loadNotionItemIntoWorkflow called", { item, targetMode });

    if (!item.script?.scenes) {
      console.log("No script scenes:", item.script);
      alert("Script not loaded yet. Please wait for scripts to load.");
      return;
    }

    const pageId = item.notion_page_id;

    // Check if we have a saved configuration for this item
    const savedConfig = configuredNotionItems[pageId];

    // Set script data - use saved edits if available, otherwise use original
    if (savedConfig?.scenes && savedConfig.scenes.length > 0) {
      console.log("Loading saved script edits for", item.title);
      setScriptId(savedConfig.scriptId || item.script.id);
      setScenes(savedConfig.scenes);
    } else {
      setScriptId(item.script.id);
      setScenes(item.script.scenes);
    }

    // Set creators - use saved if available
    if (savedConfig?.creators?.length > 0) {
      setCreators(savedConfig.creators);
    } else if (item.script.creators?.length > 0) {
      setCreators(item.script.creators);
    }

    // Load saved avatar assignments if we have them
    if (savedConfig?.avatar) {
      setAvatar(savedConfig.avatar);
    }
    if (savedConfig?.hostAvatar) {
      setHostAvatar(savedConfig.hostAvatar);
    }

    // Track current Notion page ID
    setCurrentNotionPageId(pageId);
    localStorage.setItem("currentNotionPageId", pageId);

    // Switch to the target mode and go to step 0 (script review)
    setMode(targetMode);
    setStep(0);

    console.log(`Loaded Notion item "${item.title}" into ${targetMode} workflow`);
  };

  // Save current configuration and return to Notion queue
  const saveConfigAndReturnToQueue = () => {
    if (!currentNotionPageId) {
      setMode("notion");
      return;
    }

    // Save the current configuration
    setConfiguredNotionItems(prev => ({
      ...prev,
      [currentNotionPageId]: {
        configured: true,
        mode: mode,
        scriptId: scriptId,
        scenes: scenes,
        avatar: avatar,
        hostAvatar: hostAvatar,
        creators: creators,
        timestamp: Date.now(),
      }
    }));

    console.log(`Saved configuration for Notion item ${currentNotionPageId}`);

    // Return to Notion queue
    setCurrentNotionPageId(null);
    setMode("notion");
  };

  // Generate all configured items
  const generateAllConfigured = async () => {
    const configuredIds = Object.keys(configuredNotionItems).filter(id => configuredNotionItems[id].configured);

    if (configuredIds.length === 0) {
      alert("No items configured yet. Open each item, set up avatars, and save the configuration first.");
      return;
    }

    setBatchGenerating(true);
    setBatchProgress({ current: 0, total: configuredIds.length, results: [] });

    // Build batch items for the API
    const batchItems = configuredIds.map(pageId => {
      const config = configuredNotionItems[pageId];
      const queueItem = notionQueue.find(q => q.notion_page_id === pageId);

      // Determine technique from mode
      const technique = config.mode === "debate" ? "debate"
        : config.mode === "animated" ? "animated"
        : "stage_vsl";

      return {
        notion_page_id: pageId,
        script_id: config.scriptId,
        avatar_id: config.avatar?.id || null,
        host_avatar_id: config.hostAvatar?.id || null,
        technique: technique,
        title: queueItem?.title || pageId,
      };
    });

    try {
      // Call the batch generation endpoint
      const result = await api.generateNotionBatch(batchItems);

      if (result.job_id) {
        // Poll for batch status
        const pollInterval = setInterval(async () => {
          try {
            const status = await api.getNotionBatchStatus(result.job_id);
            setBatchProgress({
              current: status.completed || 0,
              total: status.total || configuredIds.length,
              results: (status.results || []).map(r => ({
                pageId: r.notion_page_id,
                title: r.title,
                success: r.status === "completed",
                error: r.error,
              })),
            });

            if (status.status === "completed" || status.status === "failed") {
              clearInterval(pollInterval);
              setBatchGenerating(false);

              // Clear configured items that were successfully generated
              if (status.results) {
                const successIds = status.results.filter(r => r.status === "completed").map(r => r.notion_page_id);
                setConfiguredNotionItems(prev => {
                  const next = { ...prev };
                  successIds.forEach(id => delete next[id]);
                  return next;
                });
              }

              // Refresh the queue
              loadNotionQueue();
            }
          } catch (pollError) {
            console.error("Error polling batch status:", pollError);
          }
        }, 3000);
      } else {
        // Immediate result (no job_id)
        setBatchGenerating(false);
        setConfiguredNotionItems({});
        loadNotionQueue();
      }

    } catch (error) {
      console.error("Batch generation failed:", error);
      alert("Batch generation failed: " + error.message);
      setBatchGenerating(false);
    }
  };

  const fetchNotionScript = async (item) => {
    if (!item.google_doc_url) {
      alert("No Google Doc URL for this item");
      return null;
    }
    try {
      const script = await api.fetchNotionScript(item.notion_page_id, item.google_doc_url);
      // Update the queue item with the script
      setNotionQueue(prev => prev.map(i =>
        i.notion_page_id === item.notion_page_id
          ? { ...i, script, scriptFetched: true }
          : i
      ));
      return script;
    } catch (e) {
      console.error("Failed to fetch script:", e);
      alert("Failed to fetch script: " + e.message);
      return null;
    }
  };

  const fetchAllNotionScripts = async () => {
    setNotionLoading(true);
    try {
      const data = await api.fetchAllNotionScripts();
      setNotionQueue(data.items || []);
      console.log(`Fetched ${data.success_count}/${data.count} scripts`);
    } catch (e) {
      setNotionError(e.message);
    } finally {
      setNotionLoading(false);
    }
  };

  const updateNotionItemConfig = (pageId, config) => {
    setNotionQueue(prev => prev.map(item =>
      item.notion_page_id === pageId
        ? { ...item, ...config }
        : item
    ));
  };

  const toggleNotionItemSelection = (pageId) => {
    setSelectedNotionItems(prev =>
      prev.includes(pageId)
        ? prev.filter(id => id !== pageId)
        : [...prev, pageId]
    );
  };

  const selectAllNotionItems = () => {
    const allIds = notionQueue.map(i => i.notion_page_id);
    setSelectedNotionItems(allIds);
  };

  const deselectAllNotionItems = () => {
    setSelectedNotionItems([]);
  };

  const startNotionBatchGeneration = async () => {
    const selectedItems = notionQueue.filter(i => selectedNotionItems.includes(i.notion_page_id));

    // Validate all items have required fields
    const invalidItems = selectedItems.filter(i => !i.script?.id || !i.selectedAvatarId || !i.selectedTechnique);
    if (invalidItems.length > 0) {
      alert(`${invalidItems.length} items are missing configuration (script, avatar, or technique)`);
      return;
    }

    const batchItems = selectedItems.map(item => ({
      notion_page_id: item.notion_page_id,
      title: item.title,
      script_id: item.script.id,
      avatar_id: item.selectedAvatarId,
      host_avatar_id: item.selectedHostAvatarId,
      technique: item.selectedTechnique,
    }));

    try {
      const result = await api.generateNotionBatch(batchItems);
      setNotionBatchJobId(result.job_id);
      setNotionBatchStatus({ status: "started", total: batchItems.length });

      // Start polling for status
      pollNotionBatchStatus(result.job_id);
    } catch (e) {
      alert("Failed to start batch generation: " + e.message);
    }
  };

  const pollNotionBatchStatus = async (jobId) => {
    const poll = async () => {
      try {
        const status = await api.getNotionBatchStatus(jobId);
        setNotionBatchStatus(status);

        if (status.status === "complete") {
          // Refresh queue to show updated statuses
          loadNotionQueue();
        } else if (status.status !== "error") {
          // Continue polling
          setTimeout(poll, 2000);
        }
      } catch (e) {
        console.error("Batch status poll error:", e);
      }
    };
    poll();
  };

  // Debate pipeline
  const [debateJobId, setDebateJobId] = useState(null);
  const [debateStatus, setDebateStatus] = useState(null);
  const [debatePolling, setDebatePolling] = useState(false);
  const [debateGeneratingScenes, setDebateGeneratingScenes] = useState([]);  // Track which scenes are generating
  const [debateGeneratedClips, setDebateGeneratedClips] = useState([]);  // Track completed clips
  const [crowdAvatars, setCrowdAvatars] = useState([]);  // Crowd reaction avatars
  const [crowdClips, setCrowdClips] = useState([]);  // Generated crowd reaction clips
  const [generatingCrowd, setGeneratingCrowd] = useState([]);  // Track which crowd clips are generating
  const [selectedCrowdAvatars, setSelectedCrowdAvatars] = useState([]);  // Selected crowd avatars

  // Load existing debate clips and crowd avatars when entering debate mode
  useEffect(() => {
    if (mode === "debate" && scriptId) {
      api.listDebateVideos(scriptId).then(data => {
        if (data.videos?.length > 0) {
          setDebateGeneratedClips(data.videos);
          console.log(`Loaded ${data.videos.length} existing debate clips`);
        }
      }).catch(e => console.log("No existing debate clips"));

      api.listCrowdAvatars().then(data => {
        if (data.avatars?.length > 0) {
          setCrowdAvatars(data.avatars);
          console.log(`Loaded ${data.avatars.length} crowd avatars`);
        }
      }).catch(e => console.log("No crowd avatars"));

      api.listCrowdClips(scriptId).then(data => {
        if (data.clips?.length > 0) {
          setCrowdClips(data.clips);
          console.log(`Loaded ${data.clips.length} existing crowd clips`);
        }
      }).catch(e => console.log("No crowd clips"));
    }

    // Load existing stage clips when entering stage mode
    if (mode === "stage" && scriptId) {
      api.listStageVSLVideos(scriptId).then(data => {
        if (data.videos?.length > 0) {
          // Convert to clip format expected by the UI
          const clips = data.videos.map(v => ({
            clip_id: v.name.replace('stage_', '').replace(/_wide|_medium|_close/, ''),
            url: v.url,
            angle: v.name.includes('_wide') ? 'wide' : v.name.includes('_close') ? 'close' : 'medium',
          }));
          setStageGeneratedClips(clips);
          console.log(`Loaded ${clips.length} existing stage clips`);
        }
      }).catch(e => console.log("No existing stage clips"));
    }
  }, [mode, scriptId]);

  // Pixar pipeline
  const [pixarJobId, setPixarJobId] = useState(null);
  const [pixarStatus, setPixarStatus] = useState(null);
  const [pixarPolling, setPixarPolling] = useState(false);
  const [pixarCharacters, setPixarCharacters] = useState([]);
  const [pixarImages, setPixarImages] = useState([]);
  const [pixarVideos, setPixarVideos] = useState([]);
  const [selectedPixarCharacter, setSelectedPixarCharacter] = useState("heart");
  const [pixarGeneratingImage, setPixarGeneratingImage] = useState(null);
  const [pixarGeneratingVideo, setPixarGeneratingVideo] = useState(null);

  // Persist mode
  useEffect(() => {
    localStorage.setItem("mtrx_mode", JSON.stringify(mode));
  }, [mode]);

  const steps = mode === "animated"
    ? ["Script", "Avatar", "HeyGen Video", "B-roll", "Composite"]
    : mode === "stage"
    ? ["Script", "Avatar", "Generate Stage Video", "Review"]
    : mode === "debate"
    ? ["Script", "Avatar", "Generate Debate Video", "Review"]
    : mode === "pixar"
    ? ["Script", "Characters", "Generate", "Review"]
    : mode === "movie"
    ? ["Script", "Scenes", "Generate", "Review"]
    : mode === "podcast"
    ? ["Script", "Avatar", "Generate", "Stitch", "Finalize"]  // Same as Real mode
    : ["Script", "Avatar", "Generate", "Stitch", "Finalize"];

  // Load initial data
  useEffect(() => {
    loadBrands();
    loadVoices();
    checkApi();
  }, []);

  // Track if we've auto-generated for this script
  const autoGenRef = useRef(null);

  // Load avatars when on Avatar step (step 1), auto-generate if we have creators
  useEffect(() => {
    if (step === 1) {
      loadAvatars();
      if (mode === "animated") {
        loadPreapprovedAvatars();
      }
    }
  }, [step, mode]);

  // Load existing movie images/videos when job ID exists
  useEffect(() => {
    if (movieJobId && mode === "movie") {
      api.listMovieImages(movieJobId).then(data => {
        if (data.images) setMovieImages(data.images);
      }).catch(err => {
        console.log("No existing images or job expired:", err.message);
        if (err.message?.includes("Job not found")) {
          setMovieJobId(null);
          setMovieScenes([]);
        }
      });
      api.listMovieVideos(movieJobId).then(data => {
        if (data.videos) setMovieVideos(data.videos);
      }).catch(() => {});
    }
  }, [movieJobId, mode]);

  // Auto-generate avatars disabled - user clicks "Generate Both" manually
  // TODO: Re-enable once kie.ai polling endpoint is fixed

  // Clear old clips when scriptId changes (new script generated)
  const prevScriptIdRef = useRef(scriptId);
  useEffect(() => {
    if (scriptId && prevScriptIdRef.current && scriptId !== prevScriptIdRef.current) {
      console.log(`Script changed from ${prevScriptIdRef.current} to ${scriptId}, clearing clips...`);
      setClips([]);
      setExpandedClips([]);
      // Delete old clips from server
      api.deleteAllClips().catch(e => console.warn("Failed to delete old clips:", e));
    }
    prevScriptIdRef.current = scriptId;
  }, [scriptId]);

  // Load clips when on Generate step (step 2) or Stitch step (step 3)
  useEffect(() => {
    if (step === 2 || step === 3) loadClips();
  }, [step]);

  // Load expanded clips preview when entering Generate or Stitch step
  useEffect(() => {
    if ((step === 2 || step === 3) && scriptId) {
      loadExpandedClips();
    }
    // Load saved videos for stage mode on ANY step when we have a scriptId
    if (mode === "stage" && scriptId) {
      loadSavedStageVideos();
    }
  }, [step, scriptId, mode]);

  const loadSavedStageVideos = async () => {
    if (!scriptId) return;
    try {
      const data = await api.listStageVSLVideos(scriptId);
      setSavedStageVideos(data.videos || []);
      console.log(`Found ${data.count} saved stage videos`);
    } catch (e) {
      console.error("Failed to load saved videos:", e);
    }
  };

  const loadAllVideos = async () => {
    try {
      const data = await api.listAllVideos();
      setAllSavedVideos(data.videos || []);
      setVideoCounts(data.by_pipeline || {});
      setVideoProjects(data.projects || []);
      console.log(`Found ${data.count} total saved videos in ${data.project_count} projects:`, data.by_pipeline);
    } catch (e) {
      console.error("Failed to load all videos:", e);
    }
  };

  // Load all videos on mount
  useEffect(() => {
    loadAllVideos();
  }, []);

  const loadExpandedClips = async () => {
    if (!scriptId) return;
    try {
      const data = await api.getClipsPreview(scriptId);
      setExpandedClips(data.clips || []);
      console.log(`Expanded ${data.original_scenes} scenes into ${data.total_clips} clips`);
    } catch (e) {
      console.error("Failed to load clips preview:", e);
      // Fallback to original scenes if preview fails
      setExpandedClips(scenes.map((s, i) => ({
        ...s,
        clip_id: `scene_${String(s.scene_number).padStart(2, '0')}`,
        duration_seconds: s.duration_seconds || 6,
      })));
    }
  };

  const checkApi = async () => {
    try {
      const status = await api.checkHealth();
      setApiStatus(status);
    } catch (e) {
      setApiStatus({ status: "error", error: e.message });
    }
  };

  const loadBrands = async () => {
    try {
      const data = await api.listBrands();
      setBrands(data.brands);
      if (data.brands.length > 0) {
        setBrand(data.brands[0].id);
      }
    } catch (e) {
      console.error("Failed to load brands:", e);
    } finally {
      setLoadingBrands(false);
    }
  };

  const loadAvatars = async () => {
    setLoadingAvatars(true);
    try {
      const data = await api.listAvatars();
      setAvatars(data.avatars);
      if (data.avatars.length > 0 && !avatar) {
        setAvatar(data.avatars[0].id);
      }
    } catch (e) {
      console.error("Failed to load avatars:", e);
    } finally {
      setLoadingAvatars(false);
    }
  };

  const loadPreapprovedAvatars = async () => {
    console.log("[DEBUG] Loading preapproved avatars...");
    try {
      const data = await api.listPreapprovedAvatars();
      console.log("[DEBUG] Preapproved avatars loaded:", data.avatars?.length, data.avatars);
      setPreapprovedAvatars(data.avatars || []);
    } catch (e) {
      console.error("Failed to load preapproved avatars:", e);
    }
  };

  const loadClips = async () => {
    setLoadingClips(true);
    try {
      const data = await api.listClips(scriptId);
      setClips(data.clips);
    } catch (e) {
      console.error("Failed to load clips:", e);
    } finally {
      setLoadingClips(false);
    }
  };

  const loadVoices = async () => {
    try {
      const data = await api.listVoices();
      setVoices(data.voices);
    } catch (e) {
      console.error("Failed to load voices:", e);
    }
  };

  // ─── Pixar Pipeline Functions ────────────────────────────────────────────────
  const loadPixarCharacters = async () => {
    try {
      const data = await api.listPixarCharacters();
      setPixarCharacters(data.characters || []);
    } catch (e) {
      console.error("Failed to load Pixar characters:", e);
    }
  };

  const loadPixarImages = async () => {
    try {
      const data = await api.listPixarImages();
      setPixarImages(data.images || []);
    } catch (e) {
      console.error("Failed to load Pixar images:", e);
    }
  };

  const loadPixarVideos = async () => {
    try {
      const data = await api.listPixarVideos();
      setPixarVideos(data.videos || []);
    } catch (e) {
      console.error("Failed to load Pixar videos:", e);
    }
  };

  const handleGeneratePixarImage = async (characterType, pose = "intro") => {
    setPixarGeneratingImage(characterType);
    try {
      const result = await api.generatePixarImage({
        characterType,
        pose,
        numVariants: 1,
      });
      console.log("Pixar image generation started:", result);
      // Reload images after a delay (image gen takes ~30-60 seconds)
      setTimeout(loadPixarImages, 5000);
    } catch (e) {
      console.error("Failed to generate Pixar image:", e);
      alert("Failed to generate image: " + e.message);
    } finally {
      setPixarGeneratingImage(null);
    }
  };

  const handleGeneratePixarVideo = async (characterType, dialogue = null) => {
    setPixarGeneratingVideo(characterType);
    try {
      const result = await api.generatePixarScene({
        characterType,
        dialogue,
      });
      console.log("Pixar video generation started:", result);
      // Start polling for status
      if (result.job_id) {
        setPixarJobId(result.job_id);
        setPixarPolling(true);
      }
    } catch (e) {
      console.error("Failed to generate Pixar video:", e);
      alert("Failed to generate video: " + e.message);
    } finally {
      setPixarGeneratingVideo(null);
    }
  };

  // Poll Pixar job status
  useEffect(() => {
    if (!pixarPolling || !pixarJobId) return;

    const poll = async () => {
      try {
        const status = await api.getPixarJobStatus(pixarJobId);
        setPixarStatus(status);

        if (status.status === "completed" || status.status === "failed") {
          setPixarPolling(false);
          loadPixarVideos();  // Refresh videos list
        }
      } catch (e) {
        console.error("Failed to poll Pixar status:", e);
      }
    };

    poll();
    const interval = setInterval(poll, 3000);
    return () => clearInterval(interval);
  }, [pixarPolling, pixarJobId]);

  // Load Pixar data when entering Pixar mode
  useEffect(() => {
    if (mode === "pixar") {
      loadPixarCharacters();
      loadPixarImages();
      loadPixarVideos();
    }
  }, [mode]);

  const handleAddBrand = async (brandData) => {
    setAddingBrand(true);
    try {
      const result = await api.createBrand(brandData);
      await loadBrands();
      setBrand(result.id);
      setShowAddBrandModal(false);
    } catch (e) {
      console.error("Failed to add brand:", e);
      alert("Failed to add brand: " + e.message);
    } finally {
      setAddingBrand(false);
    }
  };

  const handleGenerateAvatar = async () => {
    setGeneratingAvatar(true);
    try {
      // Determine video style based on mode
      // Stage mode = realistic TED-talk style, Animated mode = Pixar style
      // Podcast mode = real talking head (never animated)
      const getVideoStyle = (creator) => {
        if (mode === "stage") return "stage";  // Realistic stage speaker
        if (mode === "debate") return "debate";  // Debate with audience
        if (mode === "animated") return "animated";  // Pixar/Disney style
        if (mode === "podcast") return "podcast";  // Force real talking head for podcast
        // For other modes, use creator's style but never animated unless explicitly animated mode
        const style = creator?.video_style || "podcast";
        return style === "animated" ? "podcast" : style;
      };

      if (creators.length >= 2) {
        // Multi-person mode: generate avatars for each creator
        console.log("[GENERATE] Creators state:", creators.map(c => ({ id: c.id, name: c.name, role: c.role })));
        console.log("[GENERATE] Full creators:", creators, "mode:", mode);

        // Add video_style to each creator
        // Don't override role - let backend default to guest/host based on index for proper positioning
        const creatorsWithStyle = creators.map((c, i) => ({
          ...c,
          video_style: getVideoStyle(c),
          // Keep style_role separate from positional role (guest/host)
          style_role: c.role || (i === 0 ? "ugc" : "podcast"),
        }));
        // Remove 'role' so backend defaults to guest (person 1) / host (person 2)
        creatorsWithStyle.forEach(c => delete c.role);

        await api.generatePodcastAvatars({
          creators: creatorsWithStyle,
          numVariants: 1,
          formatType: mode,  // Pass current mode for avatar filtering (debate, stage, animated, real)
        });
      } else if (creators.length === 1) {
        // Solo mode: use parsed creator specs
        const creator = creators[0];
        await api.generateAvatar({
          gender: creator.gender || "female",
          age: creator.age || "mid 30s",
          hair: creator.hair || undefined,
          clothing: creator.clothing || undefined,
          background: "warm_studio",
          numVariants: 1,  // Reduced from 2 - kie.ai is slow
          expression: creator.expression || undefined,
          videoStyle: getVideoStyle(creator),
          ethnicity: creator.ethnicity || undefined,
          build: creator.build || undefined,
        });
      } else {
        // Default fallback
        await api.generateAvatar({
          gender: "female",
          age: "mid 30s",
          background: "warm_studio",
          numVariants: 1,
          videoStyle: getVideoStyle(null),
        });
      }
      // Reload avatars and auto-select based on type
      const data = await api.listAvatars();
      setAvatars(data.avatars);

      if (creators.length >= 2) {
        // Multi-person mode: auto-select the most recent avatars matching format
        // For debate/stage/podcast, find newest guest and host avatars
        const formatPrefix = mode === "debate" ? "debate_" : mode === "stage" ? "stage_" : "podcast_";
        const formatAvatars = data.avatars.filter(a => a.id.toLowerCase().startsWith(formatPrefix));

        // Find most recent guest and host (they're sorted by mtime, newest first)
        const guestAvatar = formatAvatars.find(a => a.id.includes('guest'));
        const hostAvatarFound = formatAvatars.find(a => a.id.includes('host'));

        if (guestAvatar) setAvatar(guestAvatar.id);
        if (hostAvatarFound) setHostAvatar(hostAvatarFound.id);

        // Fallback: if no guest/host found, use first two format avatars
        if (!guestAvatar && formatAvatars.length > 0) setAvatar(formatAvatars[0].id);
        if (!hostAvatarFound && formatAvatars.length > 1) setHostAvatar(formatAvatars[1].id);
      } else if (data.avatars.length > 0) {
        // Solo mode: auto-select the first (most recent) avatar
        setAvatar(data.avatars[0].id);
      }
    } catch (e) {
      console.error("Failed to generate avatar:", e);
      alert("Failed to generate avatar: " + e.message);
    } finally {
      setGeneratingAvatar(false);
    }
  };

  const handleUploadAvatar = async (file) => {
    setUploadingAvatar(true);
    try {
      const result = await api.uploadAvatar(file);
      await loadAvatars();
      setAvatar(result.id);
    } catch (e) {
      console.error("Failed to upload avatar:", e);
      alert("Failed to upload avatar: " + e.message);
    } finally {
      setUploadingAvatar(false);
    }
  };

  const handleRefreshAllClips = async () => {
    // Delete all existing clips from server and regenerate from scratch
    try {
      console.log("Deleting all clips...");
      await api.deleteAllClips();
      setClips([]);
      console.log("Clips deleted, regenerating all...");
      await handleGenerateClips(true); // force regenerate all
    } catch (e) {
      console.error("Failed to refresh clips:", e);
      alert("Failed to refresh clips: " + e.message);
    }
  };

  const handleGenerateClips = async (forceRegenerate = false, limit = null) => {
    console.log("handleGenerateClips called:", { scriptId, avatar, forceRegenerate, limit });
    if (!scriptId || !avatar) {
      console.log("Missing scriptId or avatar - aborting");
      alert("Please select a script and avatar first");
      return;
    }
    if (scenes.length === 0) {
      alert("No scenes to generate");
      return;
    }

    // Check which scenes already have clips (to avoid re-billing)
    const existingClipScenes = clips
      .filter(c => c.status === "completed" || c.status === "processing")
      .map(c => c.scene_number);

    let scenesToGenerate = forceRegenerate
      ? scenes
      : scenes.filter(s => !existingClipScenes.includes(s.scene_number));

    // Apply limit if specified (for test generation)
    if (limit && limit > 0) {
      scenesToGenerate = scenesToGenerate.slice(0, limit);
    }

    if (scenesToGenerate.length === 0) {
      alert("All clips already generated! Use 'Refresh All' to regenerate.");
      return;
    }

    // Confirmation with cost estimate - Kling 3.0 pricing
    // Use expandedClips count (includes splits) for accurate cost
    const isPodcast = creators && creators.length >= 2;
    const costPerClip = 2.75;  // Kling 3.0 Pro via fal.ai ~$2.75 per clip
    const actualClipCount = limit ? Math.min(limit, expandedClips.length || scenesToGenerate.length) : (expandedClips.length || scenesToGenerate.length);
    const estimatedCost = (actualClipCount * costPerClip).toFixed(2);
    const isTest = limit !== null;
    const confirmed = window.confirm(
      `${isTest ? '🧪 TEST: ' : ''}Generate ${actualClipCount} video clips?\n\n` +
      `(${scenesToGenerate.length} scenes${isTest ? ' - TEST MODE' : ''})\n` +
      `Estimated cost: ~$${estimatedCost}\n` +
      (existingClipScenes.length > 0 && !isTest ? `(Skipping ${existingClipScenes.length} existing clips)\n` : '') +
      (isPodcast ? `\nPodcast mode: Using guest/host avatars per speaker` : '') +
      `\n\nContinue?`
    );
    if (!confirmed) return;

    // Generate scenes that need it
    setGeneratingClips(true);
    setGeneratingScenes(scenesToGenerate.map(s => s.scene_number));

    const generateScene = async (scene) => {
      try {
        // Determine which avatar to use based on scene type and speaker
        let avatarToUse = avatar;  // Default to first creator's avatar

        // Check if this is a UGC scene (hook or ugc style)
        const isUgcScene = scene.style === "ugc" || scene.scene_type === "hook";

        // Also check if speaker matches a UGC creator
        const speaker = (scene.speaker || "").toLowerCase();
        const speakerMatchesUgcCreator = creators?.some(c =>
          c.role === "ugc" && (
            c.name?.toLowerCase() === speaker ||
            c.id?.toLowerCase() === speaker ||
            speaker.includes("person 2") // Person 2 often = UGC creator
          )
        );

        // For multi-creator setups, match scene to creator role
        if (isPodcast && creators?.length >= 2) {
          // Find which creator index matches this scene
          const ugcCreatorIndex = creators.findIndex(c => c.role === "ugc");
          const podcastCreatorIndex = creators.findIndex(c => c.role === "podcast" || c.role === "host" || c.role === "guest");

          // Match by scene style OR speaker matching UGC creator
          if (isUgcScene || speakerMatchesUgcCreator) {
            // Use UGC creator's avatar
            if (ugcCreatorIndex === 0) {
              avatarToUse = avatar;
            } else if (ugcCreatorIndex === 1 && hostAvatar) {
              avatarToUse = hostAvatar;
            }
            console.log(`[AVATAR] Scene ${scene.scene_number}: UGC scene, using avatar index ${ugcCreatorIndex}`);
          } else {
            // Use podcast creator's avatar
            if (podcastCreatorIndex === 0) {
              avatarToUse = avatar;
            } else if (podcastCreatorIndex === 1 && hostAvatar) {
              avatarToUse = hostAvatar;
            }
            console.log(`[AVATAR] Scene ${scene.scene_number}: Podcast scene, using avatar index ${podcastCreatorIndex}`);
          }
        }

        const result = await api.generateClips({
          scriptId,
          avatarId: avatarToUse,
          hostAvatarId: hostAvatar,
          sceneNumbers: [scene.scene_number],
        });
        setGeneratingScenes(prev => prev.filter(n => n !== scene.scene_number));
        return { sceneNumber: scene.scene_number, success: result.results?.[0]?.status !== "failed" };
      } catch (e) {
        console.error(`Failed to generate scene ${scene.scene_number}:`, e);
        setGeneratingScenes(prev => prev.filter(n => n !== scene.scene_number));
        return { sceneNumber: scene.scene_number, success: false, error: e.message };
      }
    };

    // Run all in parallel
    const results = await Promise.all(scenesToGenerate.map(s => generateScene(s)));

    // Reload clips to show all results
    await loadClips();
    setGeneratingClips(false);

    const failures = results.filter(r => !r.success);
    if (failures.length > 0) {
      alert(`${failures.length} scene(s) failed: ${failures.map(f => f.sceneNumber).join(", ")}`);
    }
  };

  const handleGenerateScene = async (sceneNumberOrClipId) => {
    // Accept either scene_number (for Generate All) or clip_id (for individual Redo)
    const isClipId = typeof sceneNumberOrClipId === 'string';
    console.log("handleGenerateScene called:", { sceneNumberOrClipId, isClipId, scriptId, avatar });
    if (!scriptId || !avatar) {
      alert(`Please select a script and avatar first. scriptId=${scriptId}, avatar=${avatar}`);
      return;
    }

    // Find the scene/clip to determine which avatar to use
    const scene = isClipId
      ? expandedClips.find(c => c.clip_id === sceneNumberOrClipId)
      : scenes.find(s => s.scene_number === sceneNumberOrClipId);

    // Determine avatar based on scene style and creator roles
    let avatarToUse = avatar;
    const isPodcast = creators && creators.length >= 2;

    if (scene && isPodcast) {
      const isUgcScene = scene.style === "ugc" || scene.scene_type === "hook";
      const speaker = (scene.speaker || "").toLowerCase();
      const speakerMatchesUgcCreator = creators?.some(c =>
        c.role === "ugc" && (
          c.name?.toLowerCase() === speaker ||
          c.id?.toLowerCase() === speaker
        )
      );

      const ugcCreatorIndex = creators.findIndex(c => c.role === "ugc");
      const podcastCreatorIndex = creators.findIndex(c => c.role === "podcast" || c.role === "host" || c.role === "guest");

      if (isUgcScene || speakerMatchesUgcCreator) {
        avatarToUse = ugcCreatorIndex === 0 ? avatar : (ugcCreatorIndex === 1 && hostAvatar ? hostAvatar : avatar);
        console.log(`[AVATAR] Scene ${sceneNumberOrClipId}: UGC, using avatar index ${ugcCreatorIndex}`);
      } else {
        avatarToUse = podcastCreatorIndex === 0 ? avatar : (podcastCreatorIndex === 1 && hostAvatar ? hostAvatar : avatar);
        console.log(`[AVATAR] Scene ${sceneNumberOrClipId}: Podcast, using avatar index ${podcastCreatorIndex}`);
      }
    }

    setGeneratingScenes(prev => [...prev, sceneNumberOrClipId]);
    try {
      const result = await api.generateClips({
        scriptId,
        avatarId: avatarToUse,
        hostAvatarId: hostAvatar,
        sceneNumbers: isClipId ? undefined : [sceneNumberOrClipId],
        clipIds: isClipId ? [sceneNumberOrClipId] : undefined,
      });
      // Check for errors
      if (result.results?.[0]?.status === "failed") {
        alert("Video generation failed: " + (result.results[0].error || "Unknown error"));
      } else if (result.results?.[0]?.status === "success") {
        // Success - video generated
      }
      await loadClips();
    } catch (e) {
      console.error("Failed to generate scene:", e);
      alert("Failed to generate scene: " + e.message);
    } finally {
      setGeneratingScenes(prev => prev.filter(n => n !== sceneNumberOrClipId));
    }
  };

  const handleExportPrompts = () => {
    if (scenes.length === 0) {
      alert("No scenes to export");
      return;
    }
    const prompts = scenes.map(s =>
      `Scene ${s.scene_number} (${s.duration_seconds}s)\nSpeaker: ${s.speaker}\nEmotion: ${s.emotion}\nDialogue: "${s.dialogue}"\nVisual: ${s.visual_description || "N/A"}\n`
    ).join("\n---\n\n");

    const blob = new Blob([prompts], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `script_prompts_${scriptId || "draft"}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleStitchClips = async (trimPoints = {}, crossfade = 0.3) => {
    setStitchingClips(true);
    setStitchProgress(0);
    setStitchedVideo(null); // Clear old video first
    setTrimmedVideo(null); // Reset trimmed video when re-stitching
    setCaptionedVideo(null); // Reset captioned video when re-stitching
    setVoiceConvertedVideo(null); // Reset voice converted video
    try {
      const result = await api.stitchClips(trimPoints, crossfade, (progress, status) => {
        console.log(`Stitch progress: ${progress}% (${status})`);
        setStitchProgress(progress);
      });
      console.log("Stitch result:", result);
      // Add cache-busting timestamp to force browser to reload
      const videoUrl = result.url + '?t=' + Date.now();
      console.log("Setting video URL:", videoUrl);
      setStitchedVideo(videoUrl);
    } catch (e) {
      console.error("Failed to stitch clips:", e);
      alert("Failed to stitch clips: " + e.message);
    } finally {
      setStitchingClips(false);
      setStitchProgress(0);
    }
  };

  const handleVoiceConvert = async (videoPath, voiceId) => {
    setConvertingVoice(true);
    try {
      const result = await api.convertVoice({ videoPath, voiceId });
      console.log("Voice convert result:", result);
      setVoiceConvertedVideo(result);
      setSpeedUpVideo(null); // Reset speed up when voice changes
    } catch (e) {
      console.error("Failed to convert voice:", e);
      alert("Failed to convert voice: " + e.message);
    } finally {
      setConvertingVoice(false);
    }
  };

  const handleSpeedUp = async (videoPath, speed) => {
    setSpeedingUp(true);
    try {
      const result = await api.speedUpVideo({ videoPath, speed });
      console.log("Speed up result:", result);
      setSpeedUpVideo(result);
    } catch (e) {
      console.error("Failed to speed up video:", e);
      alert("Failed to speed up video: " + e.message);
    } finally {
      setSpeedingUp(false);
    }
  };

  const handleUploadVideo = async (file) => {
    setUploadingVideo(true);
    try {
      const result = await api.uploadVideo(file);
      console.log("Video upload result:", result);
      // Set as stitched video so it can be used in finalize step
      setStitchedVideo(`http://localhost:8000${result.url}`);
    } catch (e) {
      console.error("Failed to upload video:", e);
      alert("Failed to upload video: " + e.message);
    } finally {
      setUploadingVideo(false);
    }
  };

  const handleTrimComplete = (result) => {
    setTrimmedVideo(result);
    setCaptionedVideo(null); // Reset captioned video when new trim is made
  };

  const handleCaptionComplete = (result) => {
    // Add cache-busting timestamp to URL
    if (result && result.url) {
      result.url = result.url.split('?')[0] + '?t=' + Date.now();
    }
    setCaptionedVideo(result);
    setFinalVideo(null); // Reset final video when captions change
  };

  const handleFinalVideo = (result) => {
    setFinalVideo(result);
  };

  const [previewClip, setPreviewClip] = useState(null);

  const handlePreviewClip = (clip) => {
    setPreviewClip(clip);
  };

  const handleGenerateVoice = async () => {
    if (!scriptId) return;
    setGeneratingVoice(true);
    try {
      await api.generateVoice({
        scriptId,
        voiceId: voice,
        fullVoiceover: true,
      });
    } catch (e) {
      console.error("Failed to generate voice:", e);
    } finally {
      setGeneratingVoice(false);
    }
  };

  const handleStitch = async ({ transition, captionStyle, scriptId }) => {
    setStitching(true);
    try {
      const result = await api.stitchVideo({
        transition,
        addCaptions: captionStyle !== "none",
        captionStyle,
        scriptId,
        musicFile: musicFile?.name,
      });
      setFinalVideo(result);
    } catch (e) {
      console.error("Failed to stitch video:", e);
    } finally {
      setStitching(false);
    }
  };

  const handleUploadMusic = async (file) => {
    setUploadingMusic(true);
    try {
      // For now, just store the file locally - the backend will handle the actual upload during stitch
      setMusicFile(file);
    } catch (e) {
      console.error("Failed to upload music:", e);
      alert("Failed to upload music: " + e.message);
    } finally {
      setUploadingMusic(false);
    }
  };

  const handleGenerateVariation = async () => {
    if (!scriptId) {
      alert("Please generate a script first");
      return;
    }
    setGeneratingVariation(true);
    try {
      // Re-generate the script with the same parameters but request a variation
      const result = await api.generateScript({
        brandId: brand,
        formatType: format,
        awareness,
        variation: true,
      });
      setScenes(result.script.scenes);
      setScriptId(result.id);
      // Reset clips since script changed
      setClips([]);
      setFinalVideo(null);
      alert("New variation generated! Go back to step 4 to generate new clips.");
    } catch (e) {
      console.error("Failed to generate variation:", e);
      alert("Failed to generate variation: " + e.message);
    } finally {
      setGeneratingVariation(false);
    }
  };

  // ─── Animated Pipeline ─────────────────────────────────────────────────────
  const startAnimatedPipeline = async () => {
    if (!scriptId || !avatar) {
      alert("Need script and avatar first");
      return;
    }

    try {
      setAnimatedPolling(true);
      const result = await api.startAnimatedPipeline({
        scriptId,
        avatarId: avatar,
        voiceId: "pFZP5JQG7iQjIQuC4Bku", // ElevenLabs Laura
        brollProvider: "grok",
      });

      setAnimatedPipelineId(result.pipeline_id);
      setAnimatedStatus(result);

      // Poll for status
      const pollInterval = setInterval(async () => {
        try {
          const status = await api.getAnimatedPipelineStatus(result.pipeline_id);
          setAnimatedStatus(status);

          if (status.status === "complete" || status.status === "error" || status.status === "failed") {
            clearInterval(pollInterval);
            setAnimatedPolling(false);
          }
        } catch (e) {
          console.error("Poll error:", e);
        }
      }, 3000);
    } catch (e) {
      alert("Failed to start pipeline: " + e.message);
      setAnimatedPolling(false);
    }
  };

  const canNext = () => {
    // Movie mode
    if (mode === "movie") {
      if (step === 0) return movieScenes.length > 0;  // Script uploaded
      if (step === 1) return movieImages.length > 0;  // Some images generated
      if (step === 2) return movieVideos.length > 0;  // Some videos generated
      return true;
    }
    // Pixar mode
    if (mode === "pixar") {
      if (step === 0) return pixarScenes.length > 0;  // Script uploaded
      if (step === 1) return pixarImages.length > 0;  // Some images generated
      if (step === 2) return pixarVideos.length > 0;  // Some videos generated
      return true;
    }
    // Regular modes
    if (step === 0) return scenes.length > 0;  // Script step - just need scenes
    if (step === 1) {
      // Avatar step - need avatar(s) selected
      const isPodcast = creators && creators.length >= 2;
      if (isPodcast) {
        return avatar && hostAvatar;  // Need both for podcast
      }
      return avatar;  // Just guest/solo avatar
    }
    if (step === 2) {
      if (mode === "animated") {
        // HeyGen Video step - require video to be complete
        return heygenStatus?.status === "complete" && heygenStatus?.video_url;
      }
      if (mode === "stage") {
        // Stage VSL - require stage video generation to be complete
        return stageStatus?.status === "complete";
      }
      if (mode === "debate") {
        // Debate - require debate video generation to be complete
        return debateStatus?.status === "complete";
      }
      return clips.length > 0;
    }
    if (step === 3 && mode === "animated") {
      // B-roll step - require B-roll to be complete
      return brollStatus?.status === "complete" && brollStatus?.broll_clips?.length > 0;
    }
    if (step === 3 && mode === "stage") {
      // Stage Review step - just need to have completed generation
      return stageStatus?.status === "complete";
    }
    if (step === 3 && mode === "debate") {
      // Debate Review step - just need to have completed generation
      return debateStatus?.status === "complete";
    }
    if (step === 4 && mode === "animated") {
      // Composite step - require composite to be complete
      return compositeStatus?.status === "complete" && compositeStatus?.video_url;
    }
    return true;
  };

  return (
    <div style={{ minHeight: "100vh", background: C.bg, color: C.text, fontFamily: "'DM Sans', system-ui, sans-serif" }}>
      <style>{`@keyframes spin{to{transform:rotate(360deg)}} *{box-sizing:border-box} body{margin:0}`}</style>

      <nav style={{ height: 56, borderBottom: "1px solid " + C.border, display: "flex", alignItems: "center", justifyContent: "space-between", padding: "0 24px", background: "rgba(10,10,12,0.85)", backdropFilter: "blur(20px)", position: "sticky", top: 0, zIndex: 50 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
          <div
            onClick={async () => {
              if (confirm("Reset everything and start fresh?")) {
                try {
                  await api.resetAll();
                  localStorage.clear();
                  localStorage.setItem("mtrx_version", "v5_start_over");
                  window.location.reload();
                } catch (e) {
                  alert("Reset failed: " + e.message);
                }
              }
            }}
            style={{ display: "flex", alignItems: "center", gap: 8, cursor: "pointer" }}
            title="Click to reset and start fresh"
          >
            <div style={{ width: 28, height: 28, borderRadius: 8, background: "linear-gradient(135deg, #F59E0B, #EA580C)", display: "flex", alignItems: "center", justifyContent: "center" }}><Zap size={14} color="#000" /></div>
            <span style={{ fontWeight: 800, fontSize: 15, letterSpacing: -0.5 }}>MTRX</span>
            <span style={{ fontSize: 10, color: C.textFaint, fontWeight: 600, marginLeft: 2 }}>VIDEO</span>
          </div>
          <div style={{ width: 1, height: 20, background: C.border }} />
          <StepNav steps={steps} current={step} go={setStep} />
          <div style={{ width: 1, height: 20, background: C.border }} />
          {/* Mode Toggle */}
          <div style={{ display: "flex", gap: 4, background: "rgba(255,255,255,0.05)", borderRadius: 8, padding: 3 }}>
            <button
              onClick={() => setMode("real")}
              style={{
                padding: "4px 12px",
                borderRadius: 6,
                border: "none",
                background: mode === "real" ? C.amber : "transparent",
                color: mode === "real" ? "#000" : C.textMuted,
                fontSize: 11,
                fontWeight: 600,
                cursor: "pointer",
              }}
            >
              Real
            </button>
            <button
              onClick={() => setMode("animated")}
              style={{
                padding: "4px 12px",
                borderRadius: 6,
                border: "none",
                background: mode === "animated" ? "#8B5CF6" : "transparent",
                color: mode === "animated" ? "#fff" : C.textMuted,
                fontSize: 11,
                fontWeight: 600,
                cursor: "pointer",
              }}
            >
              Animated
            </button>
            <button
              onClick={() => setMode("pixar")}
              style={{
                padding: "4px 12px",
                borderRadius: 6,
                border: "none",
                background: mode === "pixar" ? "#10B981" : "transparent",
                color: mode === "pixar" ? "#fff" : C.textMuted,
                fontSize: 11,
                fontWeight: 600,
                cursor: "pointer",
              }}
            >
              Pixar
            </button>
            <button
              onClick={() => setMode("movie")}
              style={{
                padding: "4px 12px",
                borderRadius: 6,
                border: "none",
                background: mode === "movie" ? "#8B5CF6" : "transparent",
                color: mode === "movie" ? "#fff" : C.textMuted,
                fontSize: 11,
                fontWeight: 600,
                cursor: "pointer",
              }}
            >
              Movie
            </button>
            <button
              onClick={() => setMode("stage")}
              style={{
                padding: "4px 12px",
                borderRadius: 6,
                border: "none",
                background: mode === "stage" ? "#EC4899" : "transparent",
                color: mode === "stage" ? "#fff" : C.textMuted,
                fontSize: 11,
                fontWeight: 600,
                cursor: "pointer",
              }}
            >
              Stage VSL
            </button>
            <button
              onClick={() => setMode("debate")}
              style={{
                padding: "4px 12px",
                borderRadius: 6,
                border: "none",
                background: mode === "debate" ? "#EF4444" : "transparent",
                color: mode === "debate" ? "#fff" : C.textMuted,
                fontSize: 11,
                fontWeight: 600,
                cursor: "pointer",
              }}
            >
              Debate
            </button>
            <button
              onClick={() => setMode("podcast")}
              style={{
                padding: "4px 12px",
                borderRadius: 6,
                border: "none",
                background: mode === "podcast" ? "#EC4899" : "transparent",
                color: mode === "podcast" ? "#fff" : C.textMuted,
                fontSize: 11,
                fontWeight: 600,
                cursor: "pointer",
              }}
            >
              Podcast
            </button>
            <div style={{ width: 1, height: 16, background: C.border, margin: "0 4px" }} />
            <button
              onClick={() => setMode("notion")}
              style={{
                padding: "4px 12px",
                borderRadius: 6,
                border: "none",
                background: mode === "notion" ? "#06B6D4" : "transparent",
                color: mode === "notion" ? "#fff" : C.textMuted,
                fontSize: 11,
                fontWeight: 600,
                cursor: "pointer",
              }}
            >
              Notion Queue
            </button>
            <button
              onClick={() => setMode("library")}
              style={{
                padding: "4px 12px",
                borderRadius: 6,
                border: "none",
                background: mode === "library" ? "#3B82F6" : "transparent",
                color: mode === "library" ? "#fff" : C.textMuted,
                fontSize: 11,
                fontWeight: 600,
                cursor: "pointer",
              }}
            >
              Library
            </button>
          </div>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          {apiStatus && apiStatus.status !== "ok" && (
            <Badge color="amber">API: {apiStatus.missing_keys?.join(", ") || "Error"}</Badge>
          )}
          <button
            onClick={async () => {
              if (confirm("Reset everything? This will delete all clips, videos, and start fresh.")) {
                try {
                  await api.resetAll();
                  // Clear localStorage to reset all state
                  localStorage.clear();
                  localStorage.setItem("mtrx_version", "v5_start_over");
                  // Force page reload to reset all React state
                  window.location.reload();
                } catch (e) {
                  alert("Reset failed: " + e.message);
                }
              }
            }}
            style={{ width: 28, height: 28, borderRadius: 14, background: "rgba(239,68,68,0.15)", border: "1px solid rgba(239,68,68,0.3)", display: "flex", alignItems: "center", justifyContent: "center", cursor: "pointer", color: "#EF4444" }}
            title="Reset everything and start fresh"
          >
            <RefreshCw size={12} />
          </button>
          <div style={{ width: 28, height: 28, borderRadius: 14, background: "linear-gradient(135deg, rgba(245,158,11,0.25), rgba(234,88,12,0.25))", border: "1px solid rgba(245,158,11,0.2)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 10, fontWeight: 800, color: C.amber }}>H</div>
        </div>
      </nav>

      {/* Clip Preview Modal */}
      <Modal open={!!previewClip} onClose={() => setPreviewClip(null)} title="Clip Preview">
        {previewClip && (
          <div style={{ textAlign: "center" }}>
            <video
              src={`http://localhost:8000/clips/${previewClip.name}`}
              controls
              autoPlay
              style={{ width: "100%", maxHeight: 400, borderRadius: 12, background: "#000" }}
            />
            <div style={{ marginTop: 16, fontSize: 13, color: C.textMuted }}>{previewClip.name}</div>
          </div>
        )}
      </Modal>

      <main style={{ maxWidth: 1100, margin: "0 auto", padding: "32px 24px" }}>
        {/* Notion Queue Mode */}
        {mode === "notion" ? (
          <div>
            <div style={{ marginBottom: 32 }}>
              <div style={{ fontSize: 10, fontWeight: 700, color: "#06B6D4", textTransform: "uppercase", letterSpacing: 2, marginBottom: 4 }}>Notion Integration</div>
              <h1 style={{ fontSize: 26, fontWeight: 800, color: C.text, margin: 0, letterSpacing: -0.5 }}>Video Queue</h1>
            </div>

            {/* Connection Status */}
            {notionConnected === false && (
              <Alert type="error">
                Notion not connected. Check NOTION_API_KEY and NOTION_DATABASE_ID in backend/.env
              </Alert>
            )}

            {/* Action Bar */}
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 24 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                <span style={{ fontSize: 11, padding: "4px 10px", background: "rgba(6,182,212,0.15)", borderRadius: 6, color: "#06B6D4" }}>
                  {notionQueue.length} Ready for Editing
                </span>
                {notionQueue.filter(i => i.script?.scenes).length > 0 && (
                  <span style={{ fontSize: 11, padding: "4px 10px", background: C.greenBg, borderRadius: 6, color: C.green }}>
                    {notionQueue.filter(i => i.script?.scenes).length} Scripts Loaded
                  </span>
                )}
                {Object.keys(configuredNotionItems).length > 0 && (
                  <span style={{ fontSize: 11, padding: "4px 10px", background: "rgba(236,72,153,0.15)", borderRadius: 6, color: "#EC4899" }}>
                    {Object.keys(configuredNotionItems).length} Configured
                  </span>
                )}
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                <Btn variant="ghost" size="sm" onClick={loadNotionQueue} loading={notionLoading} icon={<RefreshCw size={12} />}>
                  Refresh
                </Btn>
                {Object.keys(configuredNotionItems).length > 0 && (
                  <Btn
                    variant="primary"
                    size="sm"
                    onClick={generateAllConfigured}
                    loading={batchGenerating}
                    icon={<Zap size={14} />}
                    style={{ background: "linear-gradient(135deg, #EC4899, #8B5CF6)" }}
                  >
                    Generate All ({Object.keys(configuredNotionItems).length})
                  </Btn>
                )}
              </div>
            </div>

            {/* Batch Progress */}
            {batchGenerating && (
              <Card style={{ marginBottom: 24, padding: 20, background: "rgba(236,72,153,0.05)", border: "1px solid rgba(236,72,153,0.2)" }}>
                <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 12 }}>
                  <Loader2 size={20} color="#EC4899" style={{ animation: "spin 1s linear infinite" }} />
                  <span style={{ fontSize: 14, fontWeight: 600, color: C.text }}>
                    Generating {batchProgress.current} of {batchProgress.total}...
                  </span>
                </div>
                <div style={{ height: 6, background: "rgba(255,255,255,0.1)", borderRadius: 3, overflow: "hidden" }}>
                  <div
                    style={{
                      height: "100%",
                      width: `${(batchProgress.current / batchProgress.total) * 100}%`,
                      background: "linear-gradient(90deg, #EC4899, #8B5CF6)",
                      transition: "width 0.3s ease",
                    }}
                  />
                </div>
                {batchProgress.results.length > 0 && (
                  <div style={{ marginTop: 12, fontSize: 12 }}>
                    {batchProgress.results.map((r, i) => (
                      <div key={i} style={{ display: "flex", alignItems: "center", gap: 8, marginTop: 4 }}>
                        {r.success ? (
                          <Check size={14} color={C.green} />
                        ) : (
                          <X size={14} color={C.red} />
                        )}
                        <span style={{ color: r.success ? C.green : C.red }}>{r.title}</span>
                      </div>
                    ))}
                  </div>
                )}
              </Card>
            )}

            {notionError && <Alert type="error">{notionError}</Alert>}

            {/* Queue Items */}
            {notionLoading && notionQueue.length === 0 ? (
              <Card style={{ padding: 48, textAlign: "center" }}>
                <Loader2 size={32} color={C.textDim} style={{ animation: "spin 1s linear infinite", marginBottom: 16 }} />
                <div style={{ fontSize: 14, color: C.textDim }}>Loading Notion queue...</div>
              </Card>
            ) : notionQueue.length === 0 ? (
              <Card style={{ padding: 48, textAlign: "center" }}>
                <div style={{ fontSize: 48, marginBottom: 16 }}>📋</div>
                <div style={{ fontSize: 16, fontWeight: 600, color: C.text, marginBottom: 8 }}>No videos ready for editing</div>
                <div style={{ fontSize: 12, color: C.textDim }}>Mark items as "Ready for Editing" in Notion to see them here</div>
                <Btn variant="secondary" size="sm" onClick={testNotionConnection} style={{ marginTop: 16 }}>
                  Test Connection
                </Btn>
              </Card>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
                {notionQueue.map((item, i) => {
                  const hasScript = item.script?.scenes?.length > 0;
                  const isConfigured = configuredNotionItems[item.notion_page_id]?.configured;
                  const statusColor = item.status === "Ready for Editing" ? "#06B6D4"
                    : item.status === "Processing" ? "#F59E0B"
                    : item.status === "Review" ? "#10B981"
                    : item.status === "Complete" ? "#3B82F6" : C.textDim;

                  return (
                    <Card
                      key={item.notion_page_id}
                      style={{
                        padding: 20,
                        borderLeft: isConfigured ? "3px solid #10B981" : `3px solid ${statusColor}`,
                        background: isConfigured ? "rgba(16,185,129,0.03)" : undefined,
                      }}
                    >
                      <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between" }}>
                        <div style={{ flex: 1 }}>
                          {/* Title and Status */}
                          <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 8 }}>
                            {isConfigured && (
                              <Check size={16} color="#10B981" style={{ flexShrink: 0 }} />
                            )}
                            <span style={{ fontSize: 15, fontWeight: 700, color: C.text }}>{item.title || "Untitled"}</span>
                            <span style={{ fontSize: 10, padding: "2px 8px", borderRadius: 4, background: `${statusColor}20`, color: statusColor }}>
                              {item.status}
                            </span>
                            {isConfigured && (
                              <span style={{ fontSize: 10, padding: "2px 8px", borderRadius: 4, background: "rgba(16,185,129,0.15)", color: "#10B981", fontWeight: 600 }}>
                                Configured
                              </span>
                            )}
                            {item.concept_type && (
                              <span style={{ fontSize: 10, padding: "2px 8px", borderRadius: 4, background: "rgba(255,255,255,0.05)", color: C.textDim }}>
                                {item.concept_type}
                              </span>
                            )}
                            {hasScript && (
                              <span style={{ fontSize: 10, padding: "2px 8px", borderRadius: 4, background: C.greenBg, color: C.green }}>
                                {item.script.scenes.length} scenes
                              </span>
                            )}
                          </div>

                          {/* Script Preview */}
                          {hasScript ? (
                            <div style={{ fontSize: 12, color: C.textMuted, marginBottom: 12, marginLeft: 28 }}>
                              "{item.script.scenes?.[0]?.dialogue?.slice(0, 80)}..."
                              <span style={{ marginLeft: 8, color: C.green }}>✓ {item.script.scenes?.length} scenes</span>
                            </div>
                          ) : item.script_error ? (
                            <div style={{ fontSize: 12, color: C.red, marginBottom: 12, marginLeft: 28 }}>
                              {item.script_error}
                            </div>
                          ) : item.google_doc_url ? (
                            <div style={{ fontSize: 12, color: C.textDim, marginBottom: 12, marginLeft: 28 }}>
                              <Loader2 size={12} style={{ animation: "spin 1s linear infinite" }} /> Loading script...
                            </div>
                          ) : (
                            <div style={{ fontSize: 12, color: C.red, marginBottom: 12, marginLeft: 28 }}>
                              No Google Doc URL
                            </div>
                          )}

                          {/* Open Button - Auto-detected type */}
                          {hasScript && (() => {
                            const detected = detectVideoType(item.title);
                            const savedConfig = configuredNotionItems[item.notion_page_id];
                            return (
                              <div style={{ display: "flex", alignItems: "center", gap: 12, marginLeft: isConfigured ? 0 : 28, marginTop: 12 }}>
                                <span style={{ fontSize: 10, padding: "3px 8px", borderRadius: 4, background: detected.bg, color: detected.color, fontWeight: 600 }}>
                                  {detected.code}
                                </span>
                                <Btn
                                  variant="secondary"
                                  size="sm"
                                  onClick={() => {
                                    console.log("Button clicked!", item.title, detected.mode);
                                    loadNotionItemIntoWorkflow(item, savedConfig?.mode || detected.mode);
                                  }}
                                  style={isConfigured
                                    ? { background: "rgba(16,185,129,0.15)", borderColor: "rgba(16,185,129,0.3)", color: "#10B981" }
                                    : { background: detected.bg, borderColor: `${detected.color}50`, color: detected.color }
                                  }
                                >
                                  {isConfigured ? "Edit Configuration" : `Open in ${detected.label}`}
                                </Btn>
                                {isConfigured && savedConfig && (savedConfig.avatar || savedConfig.hostAvatar) && (
                                  <span style={{ fontSize: 10, color: C.textDim }}>
                                    {[savedConfig.avatar, savedConfig.hostAvatar].filter(Boolean).length} avatar{[savedConfig.avatar, savedConfig.hostAvatar].filter(Boolean).length > 1 ? 's' : ''} assigned
                                  </span>
                                )}
                              </div>
                            );
                          })()}
                        </div>

                        {/* Due Date */}
                        {item.due_date && (
                          <div style={{ textAlign: "right" }}>
                            <div style={{ fontSize: 10, color: C.textDim }}>Due</div>
                            <div style={{ fontSize: 12, color: C.textMuted }}>{new Date(item.due_date).toLocaleDateString()}</div>
                          </div>
                        )}
                      </div>
                    </Card>
                  );
                })}
              </div>
            )}

          </div>
        ) : mode === "library" ? (
          <div>
            <div style={{ marginBottom: 32 }}>
              <div style={{ fontSize: 10, fontWeight: 700, color: C.amberDim, textTransform: "uppercase", letterSpacing: 2, marginBottom: 4 }}>Video Library</div>
              <h1 style={{ fontSize: 26, fontWeight: 800, color: C.text, margin: 0, letterSpacing: -0.5 }}>All Projects</h1>
            </div>

            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 24 }}>
              <div style={{ display: "flex", gap: 8 }}>
                {videoCounts.stage > 0 && <span style={{ fontSize: 11, padding: "4px 10px", background: "rgba(236,72,153,0.15)", borderRadius: 6, color: "#EC4899" }}>Stage: {videoCounts.stage}</span>}
                {videoCounts.debate > 0 && <span style={{ fontSize: 11, padding: "4px 10px", background: "rgba(239,68,68,0.15)", borderRadius: 6, color: "#EF4444" }}>Debate: {videoCounts.debate}</span>}
                {videoCounts.animated > 0 && <span style={{ fontSize: 11, padding: "4px 10px", background: "rgba(139,92,246,0.15)", borderRadius: 6, color: "#8B5CF6" }}>Animated: {videoCounts.animated}</span>}
                {videoCounts.real > 0 && <span style={{ fontSize: 11, padding: "4px 10px", background: "rgba(16,185,129,0.15)", borderRadius: 6, color: "#10B981" }}>Real: {videoCounts.real}</span>}
                {videoCounts.final > 0 && <span style={{ fontSize: 11, padding: "4px 10px", background: "rgba(59,130,246,0.15)", borderRadius: 6, color: "#3B82F6" }}>Final: {videoCounts.final}</span>}
              </div>
              <Btn variant="ghost" size="sm" onClick={loadAllVideos} icon={<RefreshCw size={12} />}>
                Refresh
              </Btn>
            </div>

            {videoProjects.length === 0 ? (
              <Card style={{ padding: 48, textAlign: "center" }}>
                <div style={{ fontSize: 48, marginBottom: 16 }}>📹</div>
                <div style={{ fontSize: 16, fontWeight: 600, color: C.text, marginBottom: 8 }}>No videos yet</div>
                <div style={{ fontSize: 12, color: C.textDim }}>Generate videos using Stage VSL, Debate, or Animated pipelines</div>
              </Card>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
                {videoProjects.map((project, i) => (
                  <Card key={i} style={{ padding: 20 }}>
                    <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 16 }}>
                      <div>
                        <div style={{ fontSize: 16, fontWeight: 700, color: C.text }}>{project.name}</div>
                        <div style={{ display: "flex", alignItems: "center", gap: 8, marginTop: 4 }}>
                          <span style={{
                            fontSize: 10,
                            padding: "2px 8px",
                            borderRadius: 4,
                            background: project.pipeline === "stage" ? "rgba(236,72,153,0.15)" :
                                       project.pipeline === "debate" ? "rgba(239,68,68,0.15)" :
                                       project.pipeline === "animated" ? "rgba(139,92,246,0.15)" :
                                       project.pipeline === "real" ? "rgba(16,185,129,0.15)" : "rgba(59,130,246,0.15)",
                            color: project.pipeline === "stage" ? "#EC4899" :
                                   project.pipeline === "debate" ? "#EF4444" :
                                   project.pipeline === "animated" ? "#8B5CF6" :
                                   project.pipeline === "real" ? "#10B981" : "#3B82F6"
                          }}>{project.pipeline}</span>
                          <span style={{ fontSize: 11, color: C.textDim }}>{project.videos.length} clips</span>
                          <span style={{ fontSize: 11, color: C.textDim }}>•</span>
                          <span style={{ fontSize: 11, color: C.textDim }}>{project.total_size_mb.toFixed(1)}MB total</span>
                        </div>
                      </div>
                    </div>
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(6, 1fr)", gap: 12 }}>
                      {project.videos.map((video, j) => (
                        <div key={j} style={{ padding: 8, background: "rgba(255,255,255,0.03)", borderRadius: 8, border: "1px solid " + C.border }}>
                          <video
                            src={`http://localhost:8000${video.url}`}
                            controls
                            style={{ width: "100%", borderRadius: 6, background: "#000", aspectRatio: "9/16" }}
                          />
                          <div style={{ marginTop: 6 }}>
                            <div style={{ fontSize: 9, fontWeight: 600, color: C.text, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{video.name}</div>
                            <div style={{ fontSize: 8, color: C.textDim }}>{video.size_mb}MB</div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </Card>
                ))}
              </div>
            )}
          </div>
        ) : (
          <>
            {/* Regular Step View */}
            <div style={{ marginBottom: 32 }}>
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                <div>
                  <div style={{ fontSize: 10, fontWeight: 700, color: C.amberDim, textTransform: "uppercase", letterSpacing: 2, marginBottom: 4 }}>Step {step + 1} of {steps.length}</div>
                  <h1 style={{ fontSize: 26, fontWeight: 800, color: C.text, margin: 0, letterSpacing: -0.5 }}>{steps[step]}</h1>
                </div>
                {/* Save & Return to Queue button - only show when editing a Notion item */}
                {currentNotionPageId && (
                  <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                    <span style={{ fontSize: 11, padding: "4px 10px", background: "rgba(6,182,212,0.15)", borderRadius: 6, color: "#06B6D4" }}>
                      Editing from Notion
                    </span>
                    <Btn
                      variant="secondary"
                      size="sm"
                      onClick={saveConfigAndReturnToQueue}
                      style={{ background: "rgba(16,185,129,0.15)", borderColor: "rgba(16,185,129,0.3)", color: "#10B981" }}
                    >
                      <Check size={14} style={{ marginRight: 6 }} />
                      Save & Return to Queue
                    </Btn>
                  </div>
                )}
              </div>
            </div>

            {/* Pixar Mode - Step 0: Script */}
            {step === 0 && mode === "pixar" && (
              <div>
                {/* Upload Script - PRIMARY */}
                <Card style={{ marginBottom: 24, border: pixarScriptId ? "1px solid " + C.green : "1px solid " + C.border }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
                    <div style={{ width: 40, height: 40, borderRadius: 10, background: "linear-gradient(135deg, #10B981, #059669)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                      <FileText size={20} color="#fff" />
                    </div>
                    <div>
                      <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700 }}>Upload Pixar Script</h3>
                      <p style={{ margin: 0, fontSize: 12, color: C.textMuted }}>Upload your character script (.docx)</p>
                    </div>
                  </div>

                  <input
                    type="file"
                    accept=".docx"
                    onChange={async (e) => {
                      const file = e.target.files?.[0];
                      if (!file) return;
                      try {
                        const formData = new FormData();
                        formData.append("file", file);
                        formData.append("format", "pixar");
                        const result = await fetch("http://localhost:8000/api/scripts/upload", {
                          method: "POST",
                          body: formData,
                        }).then(r => r.json());
                        if (result.script_id) {
                          setPixarScriptId(result.script_id);
                          setPixarScenes(result.scenes || []);
                          // Auto-load existing images to show matches
                          loadPixarImages();
                          console.log("Parsed Pixar script:", result);
                        }
                      } catch (err) {
                        console.error("Upload failed:", err);
                        alert("Failed to upload script: " + err.message);
                      }
                    }}
                    style={{
                      width: "100%",
                      padding: 16,
                      borderRadius: 8,
                      border: "2px dashed " + (pixarScriptId ? C.green : C.border),
                      background: "rgba(255,255,255,0.03)",
                      color: C.text,
                      cursor: "pointer",
                      marginBottom: 16,
                    }}
                  />

                  {/* Parsed Script Preview */}
                  {pixarScenes.length > 0 && (
                    <div style={{ padding: 12, background: "rgba(16,185,129,0.1)", borderRadius: 8 }}>
                      <div style={{ fontSize: 12, fontWeight: 600, color: C.green, marginBottom: 8 }}>
                        {pixarScenes.length} scenes parsed
                      </div>
                      <div style={{ maxHeight: 200, overflow: "auto" }}>
                        {pixarScenes.map((scene, i) => {
                          const charType = scene.character_type || scene.speaker?.toLowerCase();
                          const hasExistingImage = pixarImages.some(img =>
                            img.character_type === charType ||
                            img.name?.toLowerCase().includes(charType)
                          );
                          return (
                            <div key={i} style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
                              <Badge color={hasExistingImage ? "blue" : "dim"}>
                                {hasExistingImage ? "✓ " : ""}{scene.character_type || scene.speaker || scene.name}
                              </Badge>
                              <span style={{ fontSize: 10, color: C.textDim, flex: 1, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                                "{scene.dialogue?.slice(0, 50)}..."
                              </span>
                            </div>
                          );
                        })}
                      </div>
                      {pixarImages.length > 0 && (
                        <div style={{ fontSize: 10, color: C.blue, marginTop: 8 }}>
                          Blue = existing image found (will reuse unless you regenerate)
                        </div>
                      )}
                    </div>
                  )}
                </Card>

                {/* Existing Images Library */}
                {pixarImages.length > 0 && (
                  <Card style={{ marginBottom: 24 }}>
                    <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 16 }}>
                      <div>
                        <div style={{ fontSize: 13, fontWeight: 600, color: C.text }}>Existing Character Images ({pixarImages.length})</div>
                        <div style={{ fontSize: 11, color: C.textDim }}>Click to view full size. These can be reused for matching characters.</div>
                      </div>
                      <Btn variant="ghost" size="sm" icon={<RefreshCw size={12} />} onClick={loadPixarImages}>
                        Refresh
                      </Btn>
                    </div>
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(8, 1fr)", gap: 8 }}>
                      {pixarImages.slice(0, 16).map((img, i) => (
                        <div
                          key={i}
                          style={{ position: "relative", cursor: "pointer" }}
                          onClick={() => window.open(`http://localhost:8000${img.url}`, '_blank')}
                        >
                          <img
                            src={`http://localhost:8000${img.url}`}
                            alt={img.character_type || img.name}
                            style={{ width: "100%", aspectRatio: "9/16", objectFit: "cover", borderRadius: 6 }}
                          />
                          <div style={{
                            position: "absolute", bottom: 2, left: 2, right: 2,
                            fontSize: 8, background: "rgba(0,0,0,0.8)", color: "#fff",
                            padding: "2px 4px", borderRadius: 3, textAlign: "center",
                            overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap"
                          }}>
                            {img.character_type || img.name?.split('_')[0]}
                          </div>
                        </div>
                      ))}
                    </div>
                    {pixarImages.length > 16 && (
                      <div style={{ fontSize: 10, color: C.textDim, marginTop: 8, textAlign: "center" }}>
                        +{pixarImages.length - 16} more images
                      </div>
                    )}
                  </Card>
                )}

                {/* Help text */}
                <div style={{ padding: 16, background: "rgba(255,255,255,0.03)", borderRadius: 12, border: "1px solid " + C.border }}>
                  <div style={{ fontSize: 12, color: C.textMuted, marginBottom: 8 }}>Script Format:</div>
                  <div style={{ fontSize: 11, color: C.textDim, lineHeight: 1.8 }}>
                    • SHOT 1 — CHARACTER_NAME<br />
                    • [Visual description]<br />
                    • "Character dialogue here"<br /><br />
                    <span style={{ color: C.blue }}>Tip:</span> If your script uses similar character names (heart, liver, etc.), existing images will be automatically matched.
                  </div>
                </div>
              </div>
            )}

            {step === 0 && mode !== "pixar" && mode !== "movie" && <S2 scenes={scenes} setScenes={setScenes} brand={brand} setBrand={setBrand} format={format} setFormat={setFormat} awareness={awareness} setAwareness={setAwareness} scriptId={scriptId} setScriptId={setScriptId} creators={creators} setCreators={setCreators} brands={brands} loadingBrands={loadingBrands} onAddBrand={handleAddBrand} addingBrand={addingBrand} showAddModal={showAddBrandModal} setShowAddModal={setShowAddBrandModal} mode={mode} />}

            {/* Movie/Podcast Mode - Step 0: Script Upload */}
            {step === 0 && mode === "movie" && (
              <div>
                <Card style={{ marginBottom: 24, border: movieJobId ? "1px solid " + C.green : "1px solid " + C.border }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
                    <div style={{ width: 40, height: 40, borderRadius: 10, background: mode === "podcast" ? "linear-gradient(135deg, #EC4899, #DB2777)" : "linear-gradient(135deg, #8B5CF6, #7C3AED)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                      <FileText size={20} color="#fff" />
                    </div>
                    <div>
                      <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700 }}>
                        {mode === "podcast" ? "Upload Podcast Script" : "Upload Pixar Movie Script"}
                      </h3>
                      <p style={{ margin: 0, fontSize: 12, color: C.textMuted }}>
                        {mode === "podcast"
                          ? "Upload script with UGC hooks + main content (.docx)"
                          : "Upload script with scene-by-scene visual directions (.docx)"}
                      </p>
                    </div>
                  </div>

                  {movieUploading ? (
                    <div style={{
                      width: "100%",
                      padding: 32,
                      borderRadius: 8,
                      border: "2px dashed #8B5CF6",
                      background: "rgba(139,92,246,0.1)",
                      color: C.text,
                      marginBottom: 16,
                      textAlign: "center",
                    }}>
                      <Loader2 size={24} style={{ animation: "spin 1s linear infinite", marginBottom: 8 }} color="#8B5CF6" />
                      <div style={{ fontSize: 13, fontWeight: 600, color: "#8B5CF6" }}>AI is parsing your script...</div>
                      <div style={{ fontSize: 11, color: C.textDim, marginTop: 4 }}>This takes ~20-30 seconds</div>
                    </div>
                  ) : movieScenes.length > 0 ? (
                    <div style={{
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "space-between",
                      padding: "12px 16px",
                      borderRadius: 8,
                      border: "1px solid " + C.green,
                      background: "rgba(16,185,129,0.1)",
                      marginBottom: 16,
                    }}>
                      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                        <Check size={16} color={C.green} />
                        <span style={{ fontSize: 13, color: C.green, fontWeight: 600 }}>Script loaded</span>
                      </div>
                      <Btn
                        variant="ghost"
                        size="sm"
                        onClick={() => {
                          setMovieScenes([]);
                          setMovieJobId(null);
                          setMovieTitle("");
                          setMovieCharacters([]);
                          setMovieImages([]);
                          setMovieVideos([]);
                          setPodcastHooks([]);
                          // Also clear localStorage to ensure fresh state
                          localStorage.removeItem("mtrx_movieJobId");
                          localStorage.removeItem("mtrx_movieScenes");
                        }}
                      >
                        Start Over
                      </Btn>
                    </div>
                  ) : (
                    <label style={{
                      display: "block",
                      width: "100%",
                      padding: 24,
                      borderRadius: 8,
                      border: "2px dashed " + C.border,
                      background: "rgba(255,255,255,0.03)",
                      color: C.text,
                      cursor: "pointer",
                      marginBottom: 16,
                      textAlign: "center",
                    }}>
                      <Upload size={24} style={{ marginBottom: 8, opacity: 0.5 }} />
                      <div style={{ fontSize: 13, fontWeight: 600 }}>Click to upload .docx script</div>
                      <div style={{ fontSize: 11, color: C.textDim, marginTop: 4 }}>AI will parse any format</div>
                      <input
                        type="file"
                        accept=".docx"
                        onChange={async (e) => {
                          const file = e.target.files?.[0];
                          if (!file) return;
                          console.log("File selected:", file.name);
                          setMovieUploading(true);
                          try {
                            const result = await api.uploadMovieScript(file);
                            console.log("Parsed movie script:", result);
                            if (result.job_id) {
                              setMovieJobId(result.job_id);
                              setMovieScenes(result.scenes || []);
                              setMovieCharacters(result.characters || []);
                              setMovieTitle(result.title || "");
                              setMovieQuestions(result.questions || []);
                              setMovieAnswers({});
                            } else if (result.questions?.length > 0) {
                              setMovieQuestions(result.questions);
                            }
                          } catch (err) {
                            console.error("Upload failed:", err);
                            alert("Failed to upload script: " + err.message);
                          } finally {
                            setMovieUploading(false);
                          }
                        }}
                        style={{ display: "none" }}
                      />
                    </label>
                  )}

                  {/* AI Questions */}
                  {movieQuestions.length > 0 && (
                    <div style={{ padding: 16, background: "rgba(245,158,11,0.1)", borderRadius: 8, marginBottom: 16, border: "1px solid rgba(245,158,11,0.3)" }}>
                      <div style={{ fontSize: 12, fontWeight: 600, color: C.amber, marginBottom: 12, display: "flex", alignItems: "center", gap: 8 }}>
                        <AlertCircle size={14} />
                        AI has some questions to improve parsing:
                      </div>
                      {movieQuestions.map((q, i) => (
                        <div key={i} style={{ marginBottom: 12 }}>
                          <div style={{ fontSize: 11, color: C.text, marginBottom: 6 }}>{q}</div>
                          <input
                            type="text"
                            placeholder="Your answer..."
                            value={movieAnswers[q] || ""}
                            onChange={(e) => setMovieAnswers({ ...movieAnswers, [q]: e.target.value })}
                            style={{
                              width: "100%",
                              padding: "8px 12px",
                              borderRadius: 6,
                              border: "1px solid " + C.border,
                              background: "rgba(255,255,255,0.05)",
                              color: C.text,
                              fontSize: 12,
                            }}
                          />
                        </div>
                      ))}
                      <Btn
                        size="sm"
                        onClick={async () => {
                          if (!movieJobId) return;
                          try {
                            console.log("Submitting answers:", movieAnswers);
                            const result = await api.answerMovieQuestions(movieJobId, movieAnswers);
                            console.log("Answer result:", result);
                            if (result.scenes) {
                              setMovieScenes(result.scenes);
                              setMovieCharacters(result.characters || []);
                              setMovieQuestions(result.questions || []);
                              alert("Character updated with your logo choice! Now generate the character reference.");
                            } else if (result.error) {
                              alert("Error: " + result.error);
                            }
                          } catch (err) {
                            console.error("Answer error:", err);
                            alert("Failed to process answers: " + err.message);
                          }
                        }}
                        disabled={Object.keys(movieAnswers).length === 0}
                      >
                        Submit Answers
                      </Btn>
                      <span style={{ fontSize: 10, color: C.textDim, marginLeft: 12 }}>
                        Or skip to use default parsing
                      </span>
                    </div>
                  )}

                  {/* Parsed Script Preview */}
                  {movieScenes.length > 0 && (
                    <div style={{ padding: 12, background: "rgba(139,92,246,0.1)", borderRadius: 8 }}>
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
                        <div>
                          <div style={{ fontSize: 14, fontWeight: 700, color: C.text }}>{movieTitle || "Movie Script"}</div>
                          <div style={{ fontSize: 11, color: "#8B5CF6" }}>
                            {movieScenes.length} scenes • {movieCharacters.length} characters
                          </div>
                        </div>
                        {movieCharacters.length > 0 && (
                          <div style={{ display: "flex", gap: 6 }}>
                            {movieCharacters.map((c, i) => (
                              <Badge key={i} color="dim">{c.name}</Badge>
                            ))}
                          </div>
                        )}
                      </div>
                      <div style={{ maxHeight: 200, overflow: "auto" }}>
                        {movieScenes.map((scene, i) => (
                          <div key={i} style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
                            <span style={{ fontSize: 10, color: C.textDim, width: 24 }}>#{scene.scene_number}</span>
                            <Badge color={scene.speaker ? "blue" : "dim"}>{scene.speaker || "Visual"}</Badge>
                            <span style={{ fontSize: 10, color: C.text, flex: 1, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                              {scene.dialogue || scene.visual_description || scene.name}
                            </span>
                            <span style={{ fontSize: 9, color: C.textDim }}>{scene.duration}s</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </Card>

                {/* Help text - only show when no script loaded */}
                {movieScenes.length === 0 && (
                  <div style={{ padding: 16, background: "rgba(255,255,255,0.03)", borderRadius: 12, border: "1px solid " + C.border }}>
                    <div style={{ fontSize: 12, color: C.textMuted, marginBottom: 8 }}>
                      <Sparkles size={12} style={{ display: "inline", marginRight: 6 }} />
                      AI-Powered Script Parser
                    </div>
                    <div style={{ fontSize: 11, color: C.textDim, lineHeight: 1.8 }}>
                      Upload any script format - the AI will automatically detect and parse:<br /><br />
                      • <strong>Dialogue scripts:</strong> "Character: dialogue" format<br />
                      • <strong>Timestamped:</strong> [0-3s] scene directions<br />
                      • <strong>Visual:</strong> [action descriptions in brackets]<br />
                      • <strong>Mixed formats:</strong> Any combination<br /><br />
                      <span style={{ color: "#8B5CF6" }}>If unclear, the AI will ask clarifying questions.</span>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Movie Mode - Step 1: Scenes Preview */}
            {step === 1 && mode === "movie" && (
              <div>
                {/* Character References Section */}
                <Card style={{ marginBottom: 24 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
                    <div style={{ width: 40, height: 40, borderRadius: 10, background: "linear-gradient(135deg, #F59E0B, #D97706)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                      <Users size={20} color="#fff" />
                    </div>
                    <div>
                      <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700 }}>Character References</h3>
                      <p style={{ margin: 0, fontSize: 12, color: C.textMuted }}>Generate and approve character looks first</p>
                    </div>
                    <div style={{ marginLeft: "auto", display: "flex", gap: 8 }}>
                      <Btn
                        size="sm"
                        onClick={async () => {
                          if (!movieJobId || movieCharacters.length === 0) return;
                          // Generate reference image for each character
                          const charKeys = movieCharacters.map(c => `char_${c.name}`);
                          setMovieGenerating(new Set(charKeys));

                          for (const char of movieCharacters) {
                            try {
                              await api.generateCharacterReference(movieJobId, char.name);
                            } catch (err) {
                              console.error(`Character ${char.name} error:`, err);
                            }
                          }

                          // Poll for completion
                          const poll = setInterval(async () => {
                            const refsData = await api.getCharacterReferences(movieJobId);
                            if (refsData?.character_references) {
                              const refs = {};
                              for (const [name, urls] of Object.entries(refsData.character_references)) {
                                refs[name] = { urls, approved: true };
                              }
                              setMovieCharacterRefs(refs);

                              if (Object.keys(refs).length >= movieCharacters.length) {
                                clearInterval(poll);
                                setMovieGenerating(new Set());
                              }
                            }
                          }, 3000);

                          setTimeout(() => {
                            clearInterval(poll);
                            setMovieGenerating(new Set());
                          }, 300000);
                        }}
                        loading={Array.from(movieGenerating).some(k => k.startsWith("char_"))}
                        disabled={!movieJobId || movieCharacters.length === 0 || movieGenerating.size > 0}
                      >
                        Generate All Characters
                      </Btn>
                    </div>
                  </div>

                  {movieCharacters.length > 0 ? (
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(180px, 1fr))", gap: 12 }}>
                      {movieCharacters.map((char, idx) => {
                        const charRef = movieCharacterRefs[char.name];
                        const isGenerating = movieGenerating.has(`char_${char.name}`);
                        const hasImage = charRef?.urls?.length > 0;

                        return (
                          <div
                            key={idx}
                            style={{
                              padding: 12,
                              background: hasImage ? "rgba(245,158,11,0.08)" : "rgba(255,255,255,0.03)",
                              border: `1px solid ${hasImage ? "rgba(245,158,11,0.3)" : C.border}`,
                              borderRadius: 12,
                            }}
                          >
                            <div style={{ aspectRatio: "9/16", borderRadius: 8, background: "#1a1a1a", marginBottom: 8, overflow: "hidden", display: "flex", alignItems: "center", justifyContent: "center", position: "relative" }}>
                              {hasImage ? (
                                <>
                                  <img
                                    src={charRef.urls[0]}
                                    alt={char.name}
                                    style={{ width: "100%", height: "100%", objectFit: "contain" }}
                                  />
                                  <div style={{ position: "absolute", top: 4, right: 4, background: "#F59E0B", borderRadius: 10, width: 20, height: 20, display: "flex", alignItems: "center", justifyContent: "center" }}>
                                    <Check size={12} color="#fff" />
                                  </div>
                                </>
                              ) : isGenerating ? (
                                <div style={{ fontSize: 12, color: C.textMuted }}>Generating...</div>
                              ) : (
                                <div style={{ fontSize: 24, opacity: 0.3 }}>👤</div>
                              )}
                            </div>
                            <div style={{ fontSize: 12, fontWeight: 600, color: "#F59E0B", marginBottom: 4 }}>{char.name}</div>
                            <div style={{ fontSize: 10, color: C.textDim, marginBottom: 8, maxHeight: 40, overflow: "hidden" }}>
                              {char.description?.slice(0, 80)}...
                            </div>
                            <Btn
                              size="sm"
                              variant={hasImage ? "secondary" : "primary"}
                              style={{
                                width: "100%",
                                background: hasImage ? "rgba(255,255,255,0.1)" : "linear-gradient(135deg, #F59E0B, #D97706)",
                                border: hasImage ? "1px solid rgba(255,255,255,0.2)" : "none",
                              }}
                              onClick={async () => {
                                // Track the old URL so we can detect when it changes
                                const oldUrl = charRef?.urls?.[0] || null;
                                setMovieGenerating(prev => new Set([...prev, `char_${char.name}`]));
                                try {
                                  await api.generateCharacterReference(movieJobId, char.name);
                                  // Poll for this character's NEW image (different URL)
                                  const poll = setInterval(async () => {
                                    const refsData = await api.getCharacterReferences(movieJobId);
                                    const newUrls = refsData?.character_references?.[char.name];
                                    // Check if we got a NEW URL (different from old)
                                    if (newUrls && newUrls[0] !== oldUrl) {
                                      setMovieCharacterRefs(prev => ({
                                        ...prev,
                                        [char.name]: { urls: newUrls, approved: true }
                                      }));
                                      clearInterval(poll);
                                      setMovieGenerating(prev => {
                                        const next = new Set(prev);
                                        next.delete(`char_${char.name}`);
                                        return next;
                                      });
                                    }
                                  }, 3000);
                                  setTimeout(() => clearInterval(poll), 180000);
                                } catch (err) {
                                  console.error(err);
                                  setMovieGenerating(prev => {
                                    const next = new Set(prev);
                                    next.delete(`char_${char.name}`);
                                    return next;
                                  });
                                }
                              }}
                              loading={isGenerating}
                              disabled={movieGenerating.size > 0 && !isGenerating}
                            >
                              {hasImage ? "Regenerate" : "Generate"}
                            </Btn>
                          </div>
                        );
                      })}
                    </div>
                  ) : (
                    <div style={{ padding: 24, textAlign: "center", color: C.textMuted, fontSize: 12 }}>
                      No characters detected in script. Upload a script first.
                    </div>
                  )}

                  {Object.keys(movieCharacterRefs).length > 0 && Object.keys(movieCharacterRefs).length >= movieCharacters.length && (
                    <div style={{ marginTop: 16, padding: 12, background: "rgba(34,197,94,0.1)", borderRadius: 8, display: "flex", alignItems: "center", gap: 8 }}>
                      <Check size={16} color="#22C55E" />
                      <span style={{ fontSize: 12, color: "#22C55E" }}>
                        All character references ready! These will be used for scene generation.
                      </span>
                    </div>
                  )}
                </Card>

                {/* Scene Images Section */}
                <Card style={{ marginBottom: 24 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
                    <div style={{ width: 40, height: 40, borderRadius: 10, background: "linear-gradient(135deg, #8B5CF6, #7C3AED)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                      <Layers size={20} color="#fff" />
                    </div>
                    <div>
                      <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700 }}>Scene Images</h3>
                      <p style={{ margin: 0, fontSize: 12, color: C.textMuted }}>Generate images for each scene (uses character references)</p>
                    </div>
                    <div style={{ marginLeft: "auto", display: "flex", gap: 8 }}>
                      <Btn
                        size="sm"
                        variant="ghost"
                        onClick={async () => {
                          if (!movieJobId) return;
                          // Generate first 3 scenes for testing
                          const testScenes = movieScenes.slice(0, 3);
                          const sceneKeys = testScenes.map(s => `scene_${s.scene_number}`);
                          setMovieGenerating(new Set(sceneKeys));

                          for (const scene of testScenes) {
                            try {
                              await api.generateMovieSceneImage(movieJobId, scene.scene_number);
                            } catch (err) {
                              console.error(`Scene ${scene.scene_number} error:`, err);
                            }
                          }

                          // Poll for completion
                          const poll = setInterval(async () => {
                            const imgData = await api.listMovieImages(movieJobId);
                            const images = imgData.images || [];
                            setMovieImages(images);

                            const completedCount = testScenes.filter(s =>
                              images.some(img => img.name?.includes(`scene_${s.scene_number}`))
                            ).length;

                            if (completedCount >= testScenes.length) {
                              clearInterval(poll);
                              setMovieGenerating(new Set());
                            }
                          }, 3000);

                          // Timeout after 5 minutes
                          setTimeout(() => {
                            clearInterval(poll);
                            setMovieGenerating(new Set());
                          }, 300000);
                        }}
                        loading={movieGenerating.size > 0 && !movieGenerating.has("all_images")}
                        disabled={!movieJobId || movieGenerating.size > 0}
                      >
                        Test Run (First 3)
                      </Btn>
                      <div style={{ display: "flex", alignItems: "center", gap: 8, padding: "4px 8px", background: movieSequentialMode ? "rgba(34,197,94,0.1)" : "rgba(255,255,255,0.05)", borderRadius: 8, border: `1px solid ${movieSequentialMode ? "rgba(34,197,94,0.3)" : C.border}` }}>
                        <input
                          type="checkbox"
                          checked={movieSequentialMode}
                          onChange={(e) => setMovieSequentialMode(e.target.checked)}
                          style={{ accentColor: "#22C55E" }}
                        />
                        <span style={{ fontSize: 12, color: movieSequentialMode ? "#22C55E" : C.textMuted }}>
                          Sequential Mode {movieSequentialMode ? "(Better Consistency)" : "(Faster)"}
                        </span>
                      </div>
                      <Btn
                        size="sm"
                        onClick={async () => {
                          if (!movieJobId) return;
                          setMovieGenerating(new Set(["all_images"]));
                          try {
                            await api.generateMovieImages(movieJobId, false, movieSequentialMode);
                            // Poll for completion
                            const poll = setInterval(async () => {
                              const status = await api.getMovieStatus(movieJobId);
                              setMovieStatus(status);
                              if (status.status !== "generating_images") {
                                clearInterval(poll);
                                setMovieGenerating(new Set());
                                if (status.images) {
                                  const imgData = await api.listMovieImages(movieJobId);
                                  setMovieImages(imgData.images || []);
                                }
                              }
                            }, 3000);
                          } catch (err) {
                            console.error(err);
                            alert("Failed to start image generation: " + err.message);
                            setMovieGenerating(new Set());
                          }
                        }}
                        loading={movieGenerating.has("all_images")}
                        disabled={!movieJobId || movieGenerating.size > 0}
                      >
                        Generate All Images
                      </Btn>
                      <Btn
                        size="sm"
                        variant="ghost"
                        onClick={async () => {
                          if (!movieJobId) return;
                          if (!confirm(`This will regenerate ALL scene images${movieSequentialMode ? " in sequential mode (takes longer but better consistency)" : ""}. Continue?`)) return;
                          setMovieGenerating(new Set(["regenerate_all"]));
                          try {
                            // Use batch endpoint with force_regenerate=true and sequential mode
                            await api.generateMovieImages(movieJobId, true, movieSequentialMode);
                            // Poll for completion and update scenes
                            const poll = setInterval(async () => {
                              const status = await api.getMovieStatus(movieJobId);
                              // Update scenes to show new images as they complete
                              if (status.script_data?.scenes) {
                                setMovieScenes(status.script_data.scenes);
                              }
                              // Update image list
                              const imgData = await api.listMovieImages(movieJobId);
                              setMovieImages(imgData.images || []);
                              // Done when no longer generating
                              if (status.status !== "generating_images") {
                                clearInterval(poll);
                                setMovieGenerating(new Set());
                              }
                            }, 3000);
                            // Timeout after 15 minutes
                            setTimeout(() => {
                              clearInterval(poll);
                              setMovieGenerating(new Set());
                            }, 900000);
                          } catch (err) {
                            console.error(err);
                            alert("Failed to regenerate: " + err.message);
                            setMovieGenerating(new Set());
                          }
                        }}
                        loading={movieGenerating.has("regenerate_all")}
                        disabled={!movieJobId || movieGenerating.size > 0 || movieImages.length === 0}
                      >
                        Regenerate All
                      </Btn>
                    </div>
                  </div>

                  {movieScenes.length > 0 && (
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(150px, 1fr))", gap: 12 }}>
                      {movieScenes.map((scene, idx) => {
                        const sceneImage = movieImages.find(img => img.name?.includes(`scene_${scene.scene_number}`));
                        const isGenerating = movieGenerating.has(`scene_${scene.scene_number}`) || (movieGenerating.has("all_images") && !sceneImage);
                        return (
                          <div
                            key={idx}
                            style={{
                              padding: 12,
                              background: sceneImage ? "rgba(139,92,246,0.08)" : "rgba(255,255,255,0.03)",
                              border: `1px solid ${sceneImage ? "rgba(139,92,246,0.3)" : C.border}`,
                              borderRadius: 12,
                            }}
                          >
                            <div style={{ aspectRatio: "9/16", borderRadius: 8, background: "#1a1a1a", marginBottom: 8, overflow: "hidden", display: "flex", alignItems: "center", justifyContent: "center", position: "relative" }}>
                              {sceneImage ? (
                                <>
                                  <img src={`http://localhost:8000${sceneImage.url}`} alt={scene.name} style={{ width: "100%", height: "100%", objectFit: "contain" }} />
                                  <div style={{ position: "absolute", top: 4, right: 4, background: "#8B5CF6", borderRadius: 10, width: 20, height: 20, display: "flex", alignItems: "center", justifyContent: "center" }}>
                                    <Check size={12} color="#fff" />
                                  </div>
                                </>
                              ) : (
                                <div style={{ fontSize: 24, opacity: 0.3 }}>🎬</div>
                              )}
                            </div>
                            <div style={{ fontSize: 10, fontWeight: 600, color: "#8B5CF6", marginBottom: 2 }}>{scene.timestamp}</div>
                            <div style={{ fontSize: 11, fontWeight: 600, color: C.text, marginBottom: 4 }}>{scene.name}</div>
                            <Btn
                              size="sm"
                              variant={sceneImage ? "ghost" : "primary"}
                              onClick={async () => {
                                const sceneKey = `scene_${scene.scene_number}`;
                                // Remember the current image timestamp to detect new image
                                const currentImage = movieImages.find(img => img.name?.includes(`scene_${scene.scene_number}`));
                                const currentTimestamp = currentImage?.created_at || 0;

                                setMovieGenerating(prev => new Set([...prev, sceneKey]));
                                try {
                                  const result = await api.generateMovieSceneImage(movieJobId, scene.scene_number);
                                  if (result?.detail === "Job not found") {
                                    alert("Job expired. Please re-upload your script.");
                                    setMovieJobId(null);
                                    setMovieScenes([]);
                                    setMovieImages([]);
                                    setMovieGenerating(new Set());
                                    return;
                                  }
                                  // Poll for completion - look for NEWER image than before
                                  const pollForImage = setInterval(async () => {
                                    try {
                                      const imgData = await api.listMovieImages(movieJobId);
                                      const images = imgData.images || [];
                                      setMovieImages(images);
                                      // Find image for this scene that is NEWER than before
                                      const thisImage = images.find(img =>
                                        img.name?.includes(`scene_${scene.scene_number}`) &&
                                        (img.created_at || 0) > currentTimestamp
                                      );
                                      if (thisImage) {
                                        clearInterval(pollForImage);
                                        setMovieGenerating(prev => {
                                          const next = new Set(prev);
                                          next.delete(sceneKey);
                                          return next;
                                        });
                                      }
                                    } catch (pollErr) {
                                      console.error("Poll error:", pollErr);
                                    }
                                  }, 3000);
                                  // Timeout after 5 minutes
                                  setTimeout(() => {
                                    clearInterval(pollForImage);
                                    setMovieGenerating(prev => {
                                      const next = new Set(prev);
                                      next.delete(sceneKey);
                                      return next;
                                    });
                                  }, 300000);
                                } catch (err) {
                                  if (err.message?.includes("Job not found")) {
                                    alert("Job expired. Please re-upload your script.");
                                    setMovieJobId(null);
                                    setMovieScenes([]);
                                    setMovieImages([]);
                                  } else {
                                    alert("Failed to start generation: " + err.message);
                                  }
                                  setMovieGenerating(prev => {
                                    const next = new Set(prev);
                                    next.delete(sceneKey);
                                    return next;
                                  });
                                }
                              }}
                              loading={isGenerating}
                              disabled={isGenerating || movieGenerating.has("all_images") || !movieJobId}
                              style={{ width: "100%", fontSize: 10, padding: "4px 8px" }}
                            >
                              {isGenerating ? "Generating..." : sceneImage ? "Regenerate" : "Generate"}
                            </Btn>
                          </div>
                        );
                      })}
                    </div>
                  )}

                  {movieScenes.length === 0 && (
                    <div style={{ padding: 32, textAlign: "center", color: C.textDim }}>
                      No script loaded. Go back to Step 1 to upload a script.
                    </div>
                  )}
                </Card>
              </div>
            )}

            {/* Movie Mode - Step 2: Generate Videos */}
            {step === 2 && mode === "movie" && (
              <div>
                <Card style={{ marginBottom: 24 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
                    <div style={{ width: 40, height: 40, borderRadius: 10, background: "linear-gradient(135deg, #8B5CF6, #7C3AED)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                      <Video size={20} color="#fff" />
                    </div>
                    <div>
                      <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700 }}>Generate Scene Videos</h3>
                      <p style={{ margin: 0, fontSize: 12, color: C.textMuted }}>Animate each scene with Veo 3</p>
                    </div>
                    <div style={{ marginLeft: "auto", display: "flex", gap: 8, alignItems: "center" }}>
                      <select
                        value={movieTestStart}
                        onChange={(e) => setMovieTestStart(parseInt(e.target.value))}
                        style={{
                          padding: "4px 8px",
                          borderRadius: 4,
                          border: `1px solid ${C.border}`,
                          background: "#1a1a1a",
                          color: "#fff",
                          fontSize: 12,
                          WebkitAppearance: "none",
                          MozAppearance: "none",
                          appearance: "none",
                          paddingRight: 20,
                          backgroundImage: `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 12 12'%3E%3Cpath fill='%23888' d='M6 8L2 4h8z'/%3E%3C/svg%3E")`,
                          backgroundRepeat: "no-repeat",
                          backgroundPosition: "right 4px center",
                        }}
                        disabled={movieGenerating.size > 0}
                      >
                        {Array.from({ length: Math.ceil(movieScenes.length / 3) }, (_, i) => {
                          const start = i * 3 + 1;
                          const end = Math.min((i + 1) * 3, movieScenes.length);
                          return (
                            <option key={i} value={i * 3}>
                              Scenes {start}-{end}
                            </option>
                          );
                        })}
                      </select>
                      <Btn
                        size="sm"
                        variant="ghost"
                        onClick={async () => {
                          if (!movieJobId) return;
                          // Generate selected batch of 3 videos for testing
                          const testScenes = movieScenes.slice(movieTestStart, movieTestStart + 3).filter(s =>
                            movieImages.some(img => img.name?.includes(`scene_${s.scene_number}`))
                          );
                          if (testScenes.length === 0) {
                            alert("No images available for selected scenes");
                            return;
                          }
                          const sceneKeys = testScenes.map(s => `video_${s.scene_number}`);
                          setMovieGenerating(new Set(sceneKeys));

                          for (const scene of testScenes) {
                            try {
                              await api.generateMovieSceneVideo(movieJobId, scene.scene_number);
                            } catch (err) {
                              console.error(`Scene ${scene.scene_number} video error:`, err);
                            }
                          }

                          // Poll for completion
                          const poll = setInterval(async () => {
                            const vidData = await api.listMovieVideos(movieJobId);
                            const videos = vidData.videos || [];
                            setMovieVideos(videos);

                            const completedCount = testScenes.filter(s =>
                              videos.some(vid => vid.name?.includes(`scene_${s.scene_number}`))
                            ).length;

                            if (completedCount >= testScenes.length) {
                              clearInterval(poll);
                              setMovieGenerating(new Set());
                            }
                          }, 5000);

                          // Timeout after 20 minutes (Kling takes longer)
                          setTimeout(() => {
                            clearInterval(poll);
                            setMovieGenerating(new Set());
                          }, 1200000);
                        }}
                        loading={movieGenerating.size > 0 && !movieGenerating.has("all_videos")}
                        disabled={!movieJobId || movieImages.length === 0 || movieGenerating.size > 0}
                      >
                        Test Batch
                      </Btn>
                      <Btn
                        size="sm"
                        onClick={async () => {
                          if (!movieJobId) return;
                          setMovieGenerating(new Set(["all_videos"]));
                          try {
                            await api.generateMovieVideos(movieJobId);
                            const poll = setInterval(async () => {
                              const status = await api.getMovieStatus(movieJobId);
                              setMovieStatus(status);
                              if (status.status !== "generating_videos") {
                                clearInterval(poll);
                                setMovieGenerating(new Set());
                                if (status.videos) {
                                  const vidData = await api.listMovieVideos(movieJobId);
                                  setMovieVideos(vidData.videos || []);
                                }
                              }
                            }, 5000);
                          } catch (err) {
                            alert("Failed: " + err.message);
                            setMovieGenerating(new Set());
                          }
                        }}
                        loading={movieGenerating.has("all_videos")}
                        disabled={!movieJobId || movieImages.length === 0 || movieGenerating.size > 0}
                      >
                        Generate All Videos
                      </Btn>
                    </div>
                  </div>

                  {movieStatus && (
                    <div style={{ padding: 12, background: "rgba(139,92,246,0.1)", borderRadius: 8, marginBottom: 16 }}>
                      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                        {movieGenerating.size > 0 && <Loader2 size={14} style={{ animation: "spin 1s linear infinite" }} color="#8B5CF6" />}
                        <span style={{ fontSize: 12, color: "#8B5CF6" }}>
                          {movieStatus.status || "Processing..."}
                        </span>
                      </div>
                    </div>
                  )}

                  <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(180px, 1fr))", gap: 12 }}>
                    {movieScenes.map((scene, idx) => {
                      const sceneImage = movieImages.find(img => img.name?.includes(`scene_${scene.scene_number}`));
                      const sceneVideo = movieVideos.find(vid => vid.name?.includes(`scene_${scene.scene_number}`));
                      const isRegenerating = movieGenerating.has(`video_${scene.scene_number}`);
                      return (
                        <div
                          key={idx}
                          style={{
                            padding: 12,
                            background: sceneVideo ? "rgba(139,92,246,0.08)" : sceneImage ? "rgba(255,255,255,0.05)" : "rgba(255,255,255,0.02)",
                            border: `1px solid ${sceneVideo ? "rgba(139,92,246,0.3)" : C.border}`,
                            borderRadius: 12,
                          }}
                        >
                          <div style={{ aspectRatio: "9/16", borderRadius: 8, background: "#1a1a1a", marginBottom: 8, overflow: "hidden", position: "relative" }}>
                            {sceneVideo ? (
                              <video src={`http://localhost:8000${sceneVideo.url}`} controls style={{ width: "100%", height: "100%", objectFit: "contain" }} />
                            ) : sceneImage ? (
                              <img src={`http://localhost:8000${sceneImage.url}`} alt={scene.name} style={{ width: "100%", height: "100%", objectFit: "contain", opacity: 0.6 }} />
                            ) : (
                              <div style={{ width: "100%", height: "100%", display: "flex", alignItems: "center", justifyContent: "center", color: C.red, fontSize: 11 }}>
                                Need image
                              </div>
                            )}
                            {isRegenerating && (
                              <div style={{ position: "absolute", inset: 0, background: "rgba(0,0,0,0.7)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                                <Loader2 size={24} className="spin" style={{ color: "#8B5CF6" }} />
                              </div>
                            )}
                          </div>
                          <div style={{ fontSize: 10, fontWeight: 600, color: "#8B5CF6", marginBottom: 2 }}>{scene.timestamp}</div>
                          <div style={{ fontSize: 11, fontWeight: 600, color: C.text, marginBottom: 8 }}>{scene.name}</div>

                          {/* Action buttons */}
                          <div style={{ display: "flex", gap: 6 }}>
                            {sceneVideo && (
                              <button
                                onClick={() => downloadFile(sceneVideo.url, `scene_${scene.scene_number}_${scene.name.replace(/\s+/g, '_')}.mp4`)}
                                style={{
                                  flex: 1,
                                  padding: "6px 8px",
                                  background: "rgba(139,92,246,0.2)",
                                  border: "1px solid rgba(139,92,246,0.3)",
                                  borderRadius: 6,
                                  color: "#8B5CF6",
                                  fontSize: 10,
                                  fontWeight: 600,
                                  cursor: "pointer",
                                  display: "flex",
                                  alignItems: "center",
                                  justifyContent: "center",
                                  gap: 4,
                                }}
                              >
                                <Download size={12} /> Download
                              </button>
                            )}
                            {sceneImage && (
                              <button
                                onClick={async () => {
                                  if (!movieJobId || isRegenerating) return;
                                  setMovieGenerating(prev => new Set([...prev, `video_${scene.scene_number}`]));
                                  try {
                                    await api.generateMovieSceneVideo(movieJobId, scene.scene_number);
                                    // Refresh videos
                                    const status = await api.getComparisonStatus(movieJobId);
                                    if (status.videos) setMovieVideos(status.videos);
                                  } catch (err) {
                                    alert(`Failed to regenerate: ${err.message}`);
                                  } finally {
                                    setMovieGenerating(prev => {
                                      const next = new Set(prev);
                                      next.delete(`video_${scene.scene_number}`);
                                      return next;
                                    });
                                  }
                                }}
                                disabled={isRegenerating || !sceneImage}
                                style={{
                                  flex: 1,
                                  padding: "6px 8px",
                                  background: isRegenerating ? "rgba(255,255,255,0.05)" : "rgba(255,255,255,0.08)",
                                  border: `1px solid ${C.border}`,
                                  borderRadius: 6,
                                  color: isRegenerating ? C.textDim : C.text,
                                  fontSize: 10,
                                  fontWeight: 600,
                                  cursor: isRegenerating ? "wait" : "pointer",
                                  display: "flex",
                                  alignItems: "center",
                                  justifyContent: "center",
                                  gap: 4,
                                }}
                              >
                                {isRegenerating ? <Loader2 size={12} className="spin" /> : <RefreshCw size={12} />}
                                {sceneVideo ? "Redo" : "Generate"}
                              </button>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </Card>
              </div>
            )}

            {/* Movie Mode - Step 3: Review */}
            {step === 3 && mode === "movie" && (
              <div>
                <Card>
                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 16 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                      <div style={{ width: 40, height: 40, borderRadius: 10, background: "linear-gradient(135deg, #8B5CF6, #7C3AED)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                        <Eye size={20} color="#fff" />
                      </div>
                      <div>
                        <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700 }}>Review & Export</h3>
                        <p style={{ margin: 0, fontSize: 12, color: C.textMuted }}>Review generated videos and stitch together</p>
                      </div>
                    </div>
                    {movieVideos.length > 0 && (
                      <button
                        onClick={() => downloadAllVideos(movieVideos)}
                        style={{
                          padding: "8px 16px",
                          background: "rgba(139,92,246,0.2)",
                          border: "1px solid rgba(139,92,246,0.3)",
                          borderRadius: 8,
                          color: "#8B5CF6",
                          fontSize: 12,
                          fontWeight: 600,
                          cursor: "pointer",
                          display: "flex",
                          alignItems: "center",
                          gap: 6,
                        }}
                      >
                        <Download size={14} /> Download All ({movieVideos.length})
                      </button>
                    )}
                  </div>

                  <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(200px, 1fr))", gap: 16 }}>
                    {movieVideos.map((vid, idx) => {
                      // Extract scene number from video name (e.g., "scene_9_video_123.mp4" -> 9)
                      const sceneMatch = vid.name?.match(/scene_(\d+)/);
                      const sceneNum = sceneMatch ? parseInt(sceneMatch[1]) : null;
                      const isRegenerating = sceneNum && movieGenerating.has(`video_${sceneNum}`);
                      return (
                        <div key={idx} style={{ background: "rgba(255,255,255,0.03)", borderRadius: 12, overflow: "hidden", position: "relative" }}>
                          {isRegenerating && (
                            <div style={{ position: "absolute", inset: 0, background: "rgba(0,0,0,0.7)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 10 }}>
                              <Loader2 size={24} className="spin" style={{ color: "#8B5CF6" }} />
                            </div>
                          )}
                          <video src={`http://localhost:8000${vid.url}`} controls style={{ width: "100%", aspectRatio: "9/16", objectFit: "cover" }} />
                          <div style={{ padding: 8 }}>
                            <div style={{ fontSize: 11, color: C.text, fontWeight: 600, marginBottom: 6 }}>{vid.name}</div>
                            <div style={{ display: "flex", gap: 6 }}>
                              <button
                                onClick={() => downloadFile(vid.url, vid.name || `video_${idx}.mp4`)}
                                style={{
                                  flex: 1,
                                  padding: "5px 8px",
                                  background: "rgba(139,92,246,0.2)",
                                  border: "1px solid rgba(139,92,246,0.3)",
                                  borderRadius: 6,
                                  color: "#8B5CF6",
                                  fontSize: 10,
                                  fontWeight: 600,
                                  cursor: "pointer",
                                  display: "flex",
                                  alignItems: "center",
                                  justifyContent: "center",
                                  gap: 4,
                                }}
                              >
                                <Download size={10} /> Download
                              </button>
                              {sceneNum && (
                                <button
                                  onClick={async () => {
                                    if (!movieJobId || isRegenerating) return;
                                    setMovieGenerating(prev => new Set([...prev, `video_${sceneNum}`]));
                                    try {
                                      await api.generateMovieSceneVideo(movieJobId, sceneNum);
                                      // Refresh videos
                                      const status = await api.getComparisonStatus(movieJobId);
                                      if (status.videos) setMovieVideos(status.videos);
                                    } catch (err) {
                                      alert(`Failed to regenerate: ${err.message}`);
                                    } finally {
                                      setMovieGenerating(prev => {
                                        const next = new Set(prev);
                                        next.delete(`video_${sceneNum}`);
                                        return next;
                                      });
                                    }
                                  }}
                                  disabled={isRegenerating}
                                  style={{
                                    flex: 1,
                                    padding: "5px 8px",
                                    background: isRegenerating ? "rgba(255,255,255,0.05)" : "rgba(255,255,255,0.08)",
                                    border: `1px solid ${C.border}`,
                                    borderRadius: 6,
                                    color: isRegenerating ? C.textDim : C.text,
                                    fontSize: 10,
                                    fontWeight: 600,
                                    cursor: isRegenerating ? "wait" : "pointer",
                                    display: "flex",
                                    alignItems: "center",
                                    justifyContent: "center",
                                    gap: 4,
                                  }}
                                >
                                  {isRegenerating ? <Loader2 size={10} className="spin" /> : <RefreshCw size={10} />}
                                  Redo
                                </button>
                              )}
                            </div>
                          </div>
                        </div>
                      );
                    })}
                  </div>

                  {movieVideos.length === 0 && (
                    <div style={{ padding: 32, textAlign: "center", color: C.textDim }}>
                      No videos generated yet. Go back to generate scene videos.
                    </div>
                  )}

                  {/* Stitch Section */}
                  {movieVideos.length >= 2 && (
                    <div style={{ marginTop: 24, padding: 16, background: "rgba(139,92,246,0.1)", borderRadius: 12, border: "1px solid rgba(139,92,246,0.2)" }}>
                      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
                        <div>
                          <h4 style={{ margin: 0, fontSize: 14, fontWeight: 600, color: "#8B5CF6" }}>Stitch Final Video</h4>
                          <p style={{ margin: 0, fontSize: 11, color: C.textMuted }}>{movieVideos.length} clips ready to combine</p>
                        </div>
                        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                          {/* Crossfade toggle */}
                          <label style={{ display: "flex", alignItems: "center", gap: 6, cursor: "pointer" }}>
                            <input
                              type="checkbox"
                              checked={movieCrossfade}
                              onChange={(e) => setMovieCrossfade(e.target.checked)}
                              style={{ accentColor: "#8B5CF6" }}
                            />
                            <span style={{ fontSize: 11, color: movieCrossfade ? "#8B5CF6" : C.textMuted }}>
                              {movieCrossfade ? "Crossfade" : "Hard Cut"}
                            </span>
                          </label>
                          <Btn
                            onClick={async () => {
                              if (!movieJobId) return;
                              setMovieGenerating(new Set(["stitching"]));
                              try {
                                const result = await api.stitchMovieVideos(movieJobId, movieCrossfade ? 0.3 : 0);
                                if (result.status === "success") {
                                  setMovieStitchedUrl(result.url);
                                  alert(`Stitched! ${result.clips_count} clips → ${result.size_mb}MB`);
                                }
                              } catch (err) {
                                alert("Stitch failed: " + err.message);
                              } finally {
                                setMovieGenerating(new Set());
                              }
                            }}
                            loading={movieGenerating.has("stitching")}
                            disabled={movieGenerating.size > 0}
                          >
                            <Film size={14} /> Stitch All Clips
                          </Btn>
                        </div>
                      </div>

                      {movieStitchedUrl && (
                        <div style={{ marginTop: 12 }}>
                          <video
                            src={`http://localhost:8000${movieUpscaledUrl || movieStitchedUrl}`}
                            controls
                            style={{ width: "100%", maxHeight: 400, borderRadius: 8, background: "#000" }}
                          />
                          <div style={{ marginTop: 8, display: "flex", gap: 8, flexWrap: "wrap" }}>
                            <button
                              onClick={() => downloadFile(movieUpscaledUrl || movieStitchedUrl, `final_video_${movieJobId}${movieUpscaledUrl ? '_4k' : ''}.mp4`)}
                              style={{ padding: "8px 16px", background: "#8B5CF6", color: "#fff", borderRadius: 6, border: "none", fontSize: 12, fontWeight: 600, cursor: "pointer", display: "flex", alignItems: "center", gap: 6 }}
                            >
                              <Download size={12} /> Download {movieUpscaledUrl ? "4K" : "Final"} Video
                            </button>
                            {!movieUpscaledUrl && (
                              <button
                                onClick={async () => {
                                  if (!movieJobId || movieGenerating.has("upscaling")) return;
                                  setMovieGenerating(new Set(["upscaling"]));
                                  try {
                                    const result = await api.upscaleMovieVideo(movieJobId, "ffmpeg", 1920);
                                    if (result.status === "success") {
                                      setMovieUpscaledUrl(result.url);
                                      alert(`Upscaled to 4K! ${result.size_mb}MB`);
                                    }
                                  } catch (err) {
                                    alert("Upscale failed: " + err.message);
                                  } finally {
                                    setMovieGenerating(new Set());
                                  }
                                }}
                                disabled={movieGenerating.has("upscaling")}
                                style={{
                                  padding: "8px 16px",
                                  background: movieGenerating.has("upscaling") ? "rgba(255,255,255,0.05)" : "rgba(16,185,129,0.2)",
                                  border: "1px solid rgba(16,185,129,0.3)",
                                  borderRadius: 6,
                                  color: movieGenerating.has("upscaling") ? C.textDim : "#10B981",
                                  fontSize: 12,
                                  fontWeight: 600,
                                  cursor: movieGenerating.has("upscaling") ? "wait" : "pointer",
                                  display: "flex",
                                  alignItems: "center",
                                  gap: 6,
                                }}
                              >
                                {movieGenerating.has("upscaling") ? <Loader2 size={12} className="spin" /> : <Zap size={12} />}
                                {movieGenerating.has("upscaling") ? "Upscaling..." : "Upscale to 4K"}
                              </button>
                            )}
                            {movieUpscaledUrl && (
                              <button
                                onClick={() => downloadFile(movieStitchedUrl, `final_video_${movieJobId}_original.mp4`)}
                                style={{ padding: "8px 16px", background: "rgba(255,255,255,0.08)", border: `1px solid ${C.border}`, borderRadius: 6, color: C.text, fontSize: 12, fontWeight: 600, cursor: "pointer", display: "flex", alignItems: "center", gap: 6 }}
                              >
                                <Download size={12} /> Original
                              </button>
                            )}
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </Card>
              </div>
            )}

            {/* Pixar Mode - Step 1: Characters (from parsed script) */}
            {step === 1 && mode === "pixar" && (
              <div>
                <Card style={{ marginBottom: 24 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
                    <div style={{ width: 40, height: 40, borderRadius: 10, background: "linear-gradient(135deg, #10B981, #059669)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                      <Sparkles size={20} color="#fff" />
                    </div>
                    <div>
                      <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700 }}>Character Images</h3>
                      <p style={{ margin: 0, fontSize: 12, color: C.textMuted }}>
                        {pixarScenes.length > 0
                          ? `${pixarScenes.length} characters from your script`
                          : "No script loaded - go back to Step 1"}
                      </p>
                    </div>
                  </div>

                  {pixarScenes.length > 0 && (() => {
                    // Helper to find matching image (flexible matching)
                    const findMatchingImage = (charType) => {
                      const normalizedType = charType?.toLowerCase().replace(/[^a-z]/g, '');
                      return pixarImages.find((img) => {
                        const imgType = (img.character_type || img.name || '').toLowerCase().replace(/[^a-z]/g, '');
                        return imgType === normalizedType ||
                               imgType.includes(normalizedType) ||
                               normalizedType.includes(imgType);
                      });
                    };

                    const withImages = pixarScenes.filter(s => findMatchingImage(s.character_type || s.speaker));
                    const needImages = pixarScenes.filter(s => !findMatchingImage(s.character_type || s.speaker));

                    return (
                      <>
                        {/* Summary */}
                        <div style={{ display: "flex", gap: 12, marginBottom: 16 }}>
                          <div style={{ flex: 1, padding: 12, background: "rgba(16,185,129,0.1)", borderRadius: 8, border: "1px solid rgba(16,185,129,0.2)" }}>
                            <div style={{ fontSize: 20, fontWeight: 700, color: C.green }}>{withImages.length}</div>
                            <div style={{ fontSize: 10, color: C.textDim }}>Have images</div>
                          </div>
                          <div style={{ flex: 1, padding: 12, background: needImages.length > 0 ? "rgba(245,158,11,0.1)" : "rgba(255,255,255,0.03)", borderRadius: 8, border: `1px solid ${needImages.length > 0 ? "rgba(245,158,11,0.2)" : C.border}` }}>
                            <div style={{ fontSize: 20, fontWeight: 700, color: needImages.length > 0 ? C.amber : C.textDim }}>{needImages.length}</div>
                            <div style={{ fontSize: 10, color: C.textDim }}>Need images</div>
                          </div>
                        </div>

                        {/* Character grid */}
                        <div style={{ display: "grid", gridTemplateColumns: `repeat(${Math.min(pixarScenes.length, 5)}, 1fr)`, gap: 12, marginBottom: 24 }}>
                          {pixarScenes.map((scene, idx) => {
                            const charType = scene.character_type || scene.speaker?.toLowerCase() || `char_${idx}`;
                            const charImage = findMatchingImage(charType);
                            const isGenerating = pixarGeneratingImage === charType;
                            return (
                              <div
                                key={idx}
                                onClick={() => setSelectedPixarCharacter(charType)}
                                style={{
                                  padding: 12,
                                  background: charImage ? "rgba(16,185,129,0.08)" : "rgba(255,255,255,0.03)",
                                  border: `1px solid ${charImage ? "rgba(16,185,129,0.3)" : C.border}`,
                                  borderRadius: 12,
                                  cursor: "pointer",
                                  transition: "all 0.2s",
                                }}
                              >
                                <div style={{ aspectRatio: "9/16", borderRadius: 8, background: "#1a1a1a", marginBottom: 8, overflow: "hidden", display: "flex", alignItems: "center", justifyContent: "center", position: "relative" }}>
                                  {charImage ? (
                                    <>
                                      <img src={`http://localhost:8000${charImage.url}`} alt={charType} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                                      <div style={{ position: "absolute", top: 4, right: 4, background: C.green, borderRadius: 10, width: 20, height: 20, display: "flex", alignItems: "center", justifyContent: "center" }}>
                                        <Check size={12} color="#fff" />
                                      </div>
                                    </>
                                  ) : (
                                    <div style={{ fontSize: 24, opacity: 0.3 }}>🎭</div>
                                  )}
                                </div>
                                <div style={{ fontSize: 11, fontWeight: 600, color: C.text, textTransform: "capitalize", textAlign: "center", marginBottom: 4 }}>
                                  {scene.name || charType}
                                </div>
                                <div style={{ fontSize: 9, color: C.textDim, textAlign: "center", marginBottom: 8, height: 28, overflow: "hidden" }}>
                                  "{scene.dialogue?.slice(0, 40)}..."
                                </div>
                                <Btn
                                  size="sm"
                                  variant={charImage ? "ghost" : "primary"}
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    handleGeneratePixarImage(charType);
                                  }}
                                  loading={isGenerating}
                                  disabled={isGenerating}
                                  style={{ width: "100%", fontSize: 10, padding: "4px 8px" }}
                                >
                                  {isGenerating ? "..." : charImage ? "Regenerate" : "Generate New"}
                                </Btn>
                              </div>
                            );
                          })}
                        </div>
                      </>
                    );
                  })()}

                  {pixarScenes.length === 0 && (
                    <div style={{ padding: 32, textAlign: "center", color: C.textDim }}>
                      No script loaded. Go back to Step 1 to upload a script.
                    </div>
                  )}

                  <div style={{ padding: 16, background: "rgba(255,255,255,0.03)", borderRadius: 12, border: "1px solid " + C.border }}>
                    <div style={{ fontSize: 12, color: C.textMuted, marginBottom: 8 }}>Image Generation (kie.ai Nano Banana Pro):</div>
                    <div style={{ fontSize: 11, color: C.textDim, lineHeight: 1.8 }}>
                      • Characters with existing matching images show a green checkmark<br />
                      • Click "Regenerate" only if you want a new look<br />
                      • Cost: ~$0.02 per new image
                    </div>
                  </div>
                </Card>

                {pixarImages.length > 0 && (
                  <Card>
                    <Label>Generated Images ({pixarImages.length})</Label>
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(6, 1fr)", gap: 8 }}>
                      {pixarImages.map((img, i) => (
                        <div key={i} style={{ position: "relative" }}>
                          <img
                            src={`http://localhost:8000${img.url}`}
                            alt={img.character_type}
                            style={{ width: "100%", aspectRatio: "9/16", objectFit: "cover", borderRadius: 8 }}
                          />
                          <div style={{ position: "absolute", bottom: 4, left: 4, right: 4, fontSize: 9, background: "rgba(0,0,0,0.7)", color: "#fff", padding: "2px 4px", borderRadius: 4, textAlign: "center" }}>
                            {img.character_type}
                          </div>
                        </div>
                      ))}
                    </div>
                  </Card>
                )}
              </div>
            )}

            {step === 1 && mode !== "pixar" && mode !== "movie" && <S3 avatar={avatar} setAvatar={setAvatar} hostAvatar={hostAvatar} setHostAvatar={setHostAvatar} avatars={avatars} loadingAvatars={loadingAvatars} onGenerateAvatar={handleGenerateAvatar} generatingAvatar={generatingAvatar} onUploadAvatar={handleUploadAvatar} uploadingAvatar={uploadingAvatar} creators={creators} mode={mode} preapprovedAvatars={preapprovedAvatars} onRefreshAvatars={loadAvatars} />}

            {/* Pixar Mode - Step 2: Generate Videos */}
            {step === 2 && mode === "pixar" && (
              <div>
                <Card style={{ marginBottom: 24 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
                    <div style={{ width: 40, height: 40, borderRadius: 10, background: "linear-gradient(135deg, #10B981, #059669)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                      <Video size={20} color="#fff" />
                    </div>
                    <div>
                      <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700 }}>Generate Character Videos</h3>
                      <p style={{ margin: 0, fontSize: 12, color: C.textMuted }}>Create animated videos with Veo 3</p>
                    </div>
                  </div>

                  {pixarScenes.length > 0 && (() => {
                    // Helper to find matching image/video (flexible matching)
                    const findMatchingImage = (charType) => {
                      const normalizedType = charType?.toLowerCase().replace(/[^a-z]/g, '');
                      return pixarImages.find((img) => {
                        const imgType = (img.character_type || img.name || '').toLowerCase().replace(/[^a-z]/g, '');
                        return imgType === normalizedType || imgType.includes(normalizedType) || normalizedType.includes(imgType);
                      });
                    };
                    const findMatchingVideo = (charType) => {
                      const normalizedType = charType?.toLowerCase().replace(/[^a-z]/g, '');
                      return pixarVideos.find((vid) => {
                        const vidType = (vid.character_type || vid.name || '').toLowerCase().replace(/[^a-z]/g, '');
                        return vidType === normalizedType || vidType.includes(normalizedType) || normalizedType.includes(vidType);
                      });
                    };

                    const withVideos = pixarScenes.filter(s => findMatchingVideo(s.character_type || s.speaker));
                    const withImages = pixarScenes.filter(s => findMatchingImage(s.character_type || s.speaker) && !findMatchingVideo(s.character_type || s.speaker));
                    const needImages = pixarScenes.filter(s => !findMatchingImage(s.character_type || s.speaker));

                    return (
                      <>
                        {/* Summary */}
                        <div style={{ display: "flex", gap: 12, marginBottom: 16 }}>
                          <div style={{ flex: 1, padding: 12, background: "rgba(16,185,129,0.1)", borderRadius: 8, border: "1px solid rgba(16,185,129,0.2)" }}>
                            <div style={{ fontSize: 20, fontWeight: 700, color: C.green }}>{withVideos.length}</div>
                            <div style={{ fontSize: 10, color: C.textDim }}>Have videos</div>
                          </div>
                          <div style={{ flex: 1, padding: 12, background: withImages.length > 0 ? "rgba(59,130,246,0.1)" : "rgba(255,255,255,0.03)", borderRadius: 8, border: `1px solid ${withImages.length > 0 ? "rgba(59,130,246,0.2)" : C.border}` }}>
                            <div style={{ fontSize: 20, fontWeight: 700, color: withImages.length > 0 ? C.blue : C.textDim }}>{withImages.length}</div>
                            <div style={{ fontSize: 10, color: C.textDim }}>Ready to generate</div>
                          </div>
                          {needImages.length > 0 && (
                            <div style={{ flex: 1, padding: 12, background: "rgba(239,68,68,0.1)", borderRadius: 8, border: "1px solid rgba(239,68,68,0.2)" }}>
                              <div style={{ fontSize: 20, fontWeight: 700, color: C.red }}>{needImages.length}</div>
                              <div style={{ fontSize: 10, color: C.textDim }}>Need images first</div>
                            </div>
                          )}
                        </div>

                        <div style={{ display: "grid", gridTemplateColumns: `repeat(${Math.min(pixarScenes.length, 5)}, 1fr)`, gap: 12, marginBottom: 24 }}>
                          {pixarScenes.map((scene, idx) => {
                            const charType = scene.character_type || scene.speaker?.toLowerCase() || `char_${idx}`;
                            const charImage = findMatchingImage(charType);
                            const charVideo = findMatchingVideo(charType);
                            const isGenerating = pixarGeneratingVideo === charType;
                            return (
                              <div
                                key={idx}
                                style={{
                                  padding: 12,
                                  background: charVideo ? "rgba(16,185,129,0.08)" : charImage ? "rgba(59,130,246,0.08)" : "rgba(255,255,255,0.03)",
                                  border: `1px solid ${charVideo ? "rgba(16,185,129,0.3)" : charImage ? "rgba(59,130,246,0.3)" : C.border}`,
                                  borderRadius: 12,
                                }}
                              >
                                <div style={{ aspectRatio: "9/16", borderRadius: 8, background: "#1a1a1a", marginBottom: 8, overflow: "hidden", position: "relative" }}>
                                  {charVideo ? (
                                    <>
                                      <video src={`http://localhost:8000${charVideo.url}`} controls style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                                      <div style={{ position: "absolute", top: 4, right: 4, background: C.green, borderRadius: 10, width: 20, height: 20, display: "flex", alignItems: "center", justifyContent: "center" }}>
                                        <Check size={12} color="#fff" />
                                      </div>
                                    </>
                                  ) : charImage ? (
                                    <img src={`http://localhost:8000${charImage.url}`} alt={charType} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                                  ) : (
                                    <div style={{ width: "100%", height: "100%", display: "flex", alignItems: "center", justifyContent: "center", color: C.red, fontSize: 11 }}>
                                      Need image
                                    </div>
                                  )}
                                </div>
                                <div style={{ fontSize: 11, fontWeight: 600, color: C.text, textTransform: "capitalize", textAlign: "center", marginBottom: 8 }}>
                                  {scene.name || charType}
                                </div>
                                <Btn
                                  size="sm"
                                  variant={charVideo ? "ghost" : "primary"}
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    handleGeneratePixarVideo(charType, scene.dialogue);
                                  }}
                                  loading={isGenerating}
                                  disabled={isGenerating || !charImage}
                                  style={{ width: "100%", fontSize: 10, padding: "4px 8px" }}
                                >
                                  {isGenerating ? "Generating..." : charVideo ? "Regenerate" : charImage ? "Generate Video" : "Need Image"}
                                </Btn>
                              </div>
                            );
                      })}
                    </div>
                      </>
                    );
                  })()}

                  {pixarScenes.length === 0 && (
                    <div style={{ padding: 32, textAlign: "center", color: C.textDim }}>
                      No script loaded. Go back to Step 1 to upload a script.
                    </div>
                  )}

                  {pixarStatus && (
                    <div style={{ padding: 16, background: "rgba(16,185,129,0.1)", borderRadius: 12, border: "1px solid rgba(16,185,129,0.2)", marginBottom: 16 }}>
                      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                        {pixarPolling && <Loader2 size={14} style={{ animation: "spin 1s linear infinite" }} color="#10B981" />}
                        <span style={{ fontSize: 13, fontWeight: 600, color: pixarStatus.status === "completed" ? C.green : "#10B981" }}>
                          {pixarStatus.status === "completed" ? "Video generated!" : pixarStatus.status || "Processing..."}
                        </span>
                      </div>
                    </div>
                  )}

                  <div style={{ padding: 16, background: "rgba(255,255,255,0.03)", borderRadius: 12, border: "1px solid " + C.border }}>
                    <div style={{ fontSize: 12, color: C.textDim, marginBottom: 8 }}>Cost estimate:</div>
                    <div style={{ fontSize: 11, color: C.textMuted, lineHeight: 1.8 }}>
                      • Video generation (Veo 3): ~$0.50-0.70 per video<br />
                      • Full {pixarScenes.length}-character video: ~${(pixarScenes.length * 0.6).toFixed(2)} total
                    </div>
                  </div>
                </Card>
              </div>
            )}

            {/* Pixar Mode - Step 3: Review */}
            {step === 3 && mode === "pixar" && (
              <div>
                <Card style={{ marginBottom: 24 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
                    <div style={{ width: 40, height: 40, borderRadius: 10, background: "linear-gradient(135deg, #10B981, #059669)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                      <Check size={20} color="#fff" />
                    </div>
                    <div>
                      <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700 }}>Review Pixar Videos</h3>
                      <p style={{ margin: 0, fontSize: 12, color: C.textMuted }}>Your animated characters are ready</p>
                    </div>
                  </div>

                  {pixarVideos.length > 0 ? (
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 16 }}>
                      {pixarVideos.map((video, i) => (
                        <div key={i} style={{ padding: 12, background: "rgba(255,255,255,0.03)", borderRadius: 12, border: "1px solid " + C.border }}>
                          <video
                            src={`http://localhost:8000${video.url}`}
                            controls
                            style={{ width: "100%", borderRadius: 8, background: "#000" }}
                          />
                          <div style={{ fontSize: 11, color: C.textMuted, marginTop: 8, textTransform: "capitalize" }}>
                            {video.character_type || video.name}
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div style={{ padding: 32, textAlign: "center", color: C.textDim }}>
                      No videos generated yet. Go back to the Generate step.
                    </div>
                  )}
                </Card>

                <Btn
                  onClick={loadPixarVideos}
                  variant="secondary"
                  icon={<RefreshCw size={14} />}
                  style={{ marginRight: 8 }}
                >
                  Refresh Videos
                </Btn>
              </div>
            )}

            {step === 2 && mode === "real" && <S4 expandedClips={expandedClips.length > 0 ? expandedClips : []} clips={clips} loadingClips={loadingClips} onGenerateClips={handleGenerateClips} onRefreshAll={handleRefreshAllClips} generatingClips={generatingClips} onGenerateScene={handleGenerateScene} generatingScenes={generatingScenes} onExportPrompts={handleExportPrompts} onPreviewClip={handlePreviewClip} creators={creators} avatars={avatars} selectedAvatar={avatar} selectedHostAvatar={hostAvatar} scriptId={scriptId} />}
            {/* Animated Step 2: HeyGen Video */}
            {step === 2 && mode === "animated" && (
              <div>
            <Card style={{ marginBottom: 24 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
                <div style={{ width: 40, height: 40, borderRadius: 10, background: "linear-gradient(135deg, #8B5CF6, #6366F1)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                  <Video size={20} color="#fff" />
                </div>
                <div>
                  <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700 }}>Generate Avatar Video</h3>
                  <p style={{ margin: 0, fontSize: 12, color: C.textMuted }}>Upload to HeyGen and generate lip-synced talking video</p>
                </div>
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, marginBottom: 24 }}>
                <div style={{ padding: 16, background: "rgba(255,255,255,0.03)", borderRadius: 12, border: "1px solid " + C.border }}>
                  <div style={{ fontSize: 10, color: C.textDim, marginBottom: 4, textTransform: "uppercase", letterSpacing: 1 }}>Avatar</div>
                  <div style={{ fontSize: 14, fontWeight: 600, color: avatar ? C.green : C.textMuted }}>{avatar || "Not selected"}</div>
                </div>
                <div style={{ padding: 16, background: "rgba(255,255,255,0.03)", borderRadius: 12, border: "1px solid " + C.border }}>
                  <div style={{ fontSize: 10, color: C.textDim, marginBottom: 4, textTransform: "uppercase", letterSpacing: 1 }}>Scenes</div>
                  <div style={{ fontSize: 14, fontWeight: 600, color: C.text }}>{scenes.length} scenes</div>
                </div>
              </div>

              {/* Provider Selector */}
              <div style={{ marginBottom: 24 }}>
                <label style={{ fontSize: 12, fontWeight: 600, color: C.text, display: "block", marginBottom: 8 }}>
                  Video Provider
                </label>
                <div style={{ display: "flex", gap: 8 }}>
                  <button
                    onClick={() => setVideoProvider("replicate")}
                    disabled={heygenPolling || heygenStatus}
                    style={{
                      flex: 1,
                      padding: "12px 16px",
                      background: videoProvider === "replicate" ? "rgba(34,197,94,0.2)" : "rgba(255,255,255,0.05)",
                      border: `1px solid ${videoProvider === "replicate" ? "rgba(34,197,94,0.5)" : C.border}`,
                      borderRadius: 8,
                      color: videoProvider === "replicate" ? "#22C55E" : C.textMuted,
                      fontSize: 13,
                      fontWeight: 600,
                      cursor: heygenPolling || heygenStatus ? "not-allowed" : "pointer",
                    }}
                  >
                    Replicate
                  </button>
                  <button
                    onClick={() => setVideoProvider("heygen")}
                    disabled={heygenPolling || heygenStatus}
                    style={{
                      flex: 1,
                      padding: "12px 16px",
                      background: videoProvider === "heygen" ? "rgba(139,92,246,0.2)" : "rgba(255,255,255,0.05)",
                      border: `1px solid ${videoProvider === "heygen" ? "rgba(139,92,246,0.5)" : C.border}`,
                      borderRadius: 8,
                      color: videoProvider === "heygen" ? "#A78BFA" : C.textMuted,
                      fontSize: 13,
                      fontWeight: 600,
                      cursor: heygenPolling || heygenStatus ? "not-allowed" : "pointer",
                    }}
                  >
                    HeyGen API
                  </button>
                  <button
                    onClick={() => setVideoProvider("upload")}
                    disabled={heygenPolling || heygenStatus}
                    style={{
                      flex: 1,
                      padding: "12px 16px",
                      background: videoProvider === "upload" ? "rgba(59,130,246,0.2)" : "rgba(255,255,255,0.05)",
                      border: `1px solid ${videoProvider === "upload" ? "rgba(59,130,246,0.5)" : C.border}`,
                      borderRadius: 8,
                      color: videoProvider === "upload" ? "#60A5FA" : C.textMuted,
                      fontSize: 13,
                      fontWeight: 600,
                      cursor: heygenPolling || heygenStatus ? "not-allowed" : "pointer",
                    }}
                  >
                    Upload Video
                  </button>
                </div>
                {videoProvider === "replicate" && (
                  <div style={{ marginTop: 12 }}>
                    <select
                      value={replicateModel}
                      onChange={(e) => setReplicateModel(e.target.value)}
                      disabled={heygenPolling || heygenStatus}
                      style={{
                        width: "100%",
                        padding: "10px 12px",
                        background: "rgba(255,255,255,0.05)",
                        border: "1px solid " + C.border,
                        borderRadius: 8,
                        color: C.text,
                        fontSize: 13,
                      }}
                    >
                      <option value="wav2lip" style={{ background: C.bg }}>Wav2Lip (Recommended - Best Quality)</option>
                      <option value="sadtalker" style={{ background: C.bg }}>SadTalker (Full Head Motion)</option>
                      <option value="liveportrait" style={{ background: C.bg }}>LivePortrait (Slower)</option>
                    </select>
                  </div>
                )}
              </div>

              <div style={{ padding: 16, background: videoProvider === "replicate" ? "rgba(34,197,94,0.1)" : "rgba(139,92,246,0.1)", borderRadius: 12, border: `1px solid ${videoProvider === "replicate" ? "rgba(34,197,94,0.2)" : "rgba(139,92,246,0.2)"}`, marginBottom: 24 }}>
                <div style={{ fontSize: 12, color: videoProvider === "replicate" ? "#22C55E" : "#A78BFA", marginBottom: 8 }}>This step will:</div>
                <div style={{ fontSize: 11, color: C.textMuted, lineHeight: 1.8 }}>
                  1. {videoProvider === "heygen" ? "Upload avatar image to HeyGen" : "Send avatar to Replicate"}<br />
                  2. Generate ElevenLabs voiceover<br />
                  3. Create lip-synced talking video {videoProvider === "heygen" ? "(green screen)" : ""}<br />
                  4. Output: Avatar video ready for compositing
                </div>
              </div>

              {/* Voice Selector with Preview */}
              <div style={{ marginBottom: 24 }}>
                <label style={{ fontSize: 12, fontWeight: 600, color: C.text, display: "block", marginBottom: 8 }}>
                  ElevenLabs Voice
                </label>
                <div style={{ display: "flex", gap: 8 }}>
                  <select
                    value={selectedVoice}
                    onChange={(e) => setSelectedVoice(e.target.value)}
                    disabled={heygenPolling || heygenStatus}
                    style={{
                      flex: 1,
                      padding: "12px 16px",
                      background: "rgba(255,255,255,0.05)",
                      border: "1px solid " + C.border,
                      borderRadius: 8,
                      color: C.text,
                      fontSize: 14,
                      cursor: heygenPolling || heygenStatus ? "not-allowed" : "pointer",
                      opacity: heygenPolling || heygenStatus ? 0.6 : 1,
                    }}
                  >
                    {voices.length > 0 ? (
                      voices.map((v) => (
                        <option key={v.id} value={v.id} style={{ background: C.bg }}>
                          {v.name} {v.gender ? `(${v.gender})` : ""} - {v.style || "General"}
                        </option>
                      ))
                    ) : (
                      <option value="pFZP5JQG7iQjIQuC4Bku">Laura (default)</option>
                    )}
                  </select>
                  <button
                    onClick={() => {
                      const voice = voices.find(v => v.id === selectedVoice);
                      if (voice?.preview_url) {
                        const audio = new Audio(voice.preview_url);
                        audio.play();
                      } else {
                        alert("No preview available for this voice");
                      }
                    }}
                    disabled={heygenPolling || heygenStatus}
                    style={{
                      padding: "12px 16px",
                      background: "rgba(139,92,246,0.2)",
                      border: "1px solid rgba(139,92,246,0.3)",
                      borderRadius: 8,
                      color: "#A78BFA",
                      fontSize: 13,
                      fontWeight: 600,
                      cursor: heygenPolling || heygenStatus ? "not-allowed" : "pointer",
                      opacity: heygenPolling || heygenStatus ? 0.6 : 1,
                      display: "flex",
                      alignItems: "center",
                      gap: 6,
                    }}
                  >
                    <Volume2 size={16} /> Preview
                  </button>
                </div>
                {voices.find(v => v.id === selectedVoice)?.style && (
                  <div style={{ fontSize: 11, color: C.textDim, marginTop: 6 }}>
                    {voices.find(v => v.id === selectedVoice)?.name}: {voices.find(v => v.id === selectedVoice)?.style}
                  </div>
                )}
              </div>

              {!heygenStatus && videoProvider === "upload" && (
                <div style={{ marginTop: 16 }}>
                  <div
                    style={{
                      border: "2px dashed " + C.border,
                      borderRadius: 12,
                      padding: 32,
                      textAlign: "center",
                      background: "rgba(59,130,246,0.05)",
                      cursor: "pointer",
                    }}
                    onClick={() => document.getElementById("upload-heygen-video").click()}
                  >
                    <Upload size={32} color="#60A5FA" style={{ marginBottom: 12 }} />
                    <div style={{ fontSize: 14, fontWeight: 600, color: C.text, marginBottom: 4 }}>
                      Upload Avatar Video
                    </div>
                    <div style={{ fontSize: 12, color: C.textMuted }}>
                      Upload a video from HeyGen website or any green-screen avatar video
                    </div>
                  </div>
                  <input
                    id="upload-heygen-video"
                    type="file"
                    accept="video/*"
                    style={{ display: "none" }}
                    onChange={async (e) => {
                      const file = e.target.files?.[0];
                      if (!file) return;
                      try {
                        setHeygenPolling(true);
                        const result = await api.uploadHeygenVideo(file, scriptId);
                        setHeygenStatus({
                          status: "complete",
                          video_url: result.video_url,
                          duration: result.duration,
                        });
                        setHeygenPolling(false);
                      } catch (err) {
                        alert("Upload failed: " + err.message);
                        setHeygenPolling(false);
                      }
                    }}
                  />
                  {heygenPolling && (
                    <div style={{ marginTop: 16, display: "flex", alignItems: "center", gap: 8 }}>
                      <Loader2 size={14} style={{ animation: "spin 1s linear infinite" }} color="#60A5FA" />
                      <span style={{ fontSize: 13, color: "#60A5FA" }}>Uploading...</span>
                    </div>
                  )}
                </div>
              )}

              {!heygenStatus && videoProvider !== "upload" && (
                <Btn
                  onClick={async () => {
                    try {
                      setHeygenPolling(true);
                      let result;

                      if (videoProvider === "replicate") {
                        // Use Replicate (SadTalker/LivePortrait) - NO content filtering
                        result = await api.startReplicateVideo({
                          scriptId,
                          avatarId: avatar,
                          voiceId: selectedVoice,
                          model: replicateModel,
                        });
                      } else {
                        // Use HeyGen (has strict content filter)
                        result = await api.startHeygenVideo({
                          scriptId,
                          avatarId: avatar,
                          voiceId: selectedVoice,
                        });
                      }

                      setHeygenJobId(result.job_id);
                      setHeygenStatus({ status: "started", stage: "initializing" });

                      // Poll for status
                      const pollInterval = setInterval(async () => {
                        try {
                          const status = videoProvider === "replicate"
                            ? await api.getReplicateVideoStatus(result.job_id)
                            : await api.getHeygenVideoStatus(result.job_id);
                          setHeygenStatus(status);
                          if (status.status === "complete" || status.status === "error") {
                            clearInterval(pollInterval);
                            setHeygenPolling(false);
                          }
                        } catch (e) {
                          console.error("Poll error:", e);
                        }
                      }, 3000);
                    } catch (e) {
                      alert("Error: " + e.message);
                      setHeygenPolling(false);
                    }
                  }}
                  disabled={!scriptId || !avatar || heygenPolling}
                  loading={heygenPolling}
                  icon={<Play size={14} />}
                  style={{ width: "100%", background: videoProvider === "replicate" ? "linear-gradient(135deg, #22C55E, #16A34A)" : "linear-gradient(135deg, #8B5CF6, #6366F1)" }}
                >
                  {videoProvider === "replicate"
                    ? `Generate ${replicateModel === "wav2lip" ? "Wav2Lip" : replicateModel === "sadtalker" ? "SadTalker" : "LivePortrait"} Video (~$0.10)`
                    : "Generate HeyGen Video (~$5)"}
                </Btn>
              )}

              {heygenStatus && (
                <div style={{ marginTop: 16 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 12 }}>
                    {heygenPolling && <Loader2 size={14} style={{ animation: "spin 1s linear infinite" }} color="#8B5CF6" />}
                    <span style={{ fontSize: 13, fontWeight: 600, color: heygenStatus.status === "complete" ? C.green : "#8B5CF6" }}>
                      {heygenStatus.status === "complete" ? "Complete!" : heygenStatus.stage || heygenStatus.status}
                    </span>
                    {heygenStatus.progress > 0 && (
                      <span style={{ fontSize: 11, color: C.textDim }}>({heygenStatus.progress}%)</span>
                    )}
                  </div>

                  {heygenStatus.video_url && (
                    <div style={{ marginTop: 16 }}>
                      <div style={{ fontSize: 12, fontWeight: 600, color: C.text, marginBottom: 8 }}>Avatar Video (Green Screen):</div>
                      <video
                        src={`http://localhost:8000${heygenStatus.video_url}`}
                        controls
                        style={{ width: "100%", borderRadius: 12, background: "#000" }}
                      />
                    </div>
                  )}

                  {heygenStatus.errors?.length > 0 && (
                    <Alert type="error">{heygenStatus.errors[0]}</Alert>
                  )}
                </div>
              )}
            </Card>

            <div style={{ fontSize: 11, color: C.textDim, textAlign: "center" }}>
              {heygenStatus?.status === "complete"
                ? "Review the avatar video, then continue to generate B-roll"
                : "After generation, review the avatar video before generating B-roll"}
            </div>
          </div>
        )}

        {/* Stage VSL Step 2: Generate Stage Video (Podcast-style clip list) */}
        {step === 2 && mode === "stage" && (
          <div>
            <Card style={{ marginBottom: 24 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
                <div style={{ width: 40, height: 40, borderRadius: 10, background: "linear-gradient(135deg, #EC4899, #DB2777)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                  <Presentation size={20} color="#fff" />
                </div>
                <div>
                  <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700 }}>Generate Stage VSL</h3>
                  <p style={{ margin: 0, fontSize: 12, color: C.textMuted }}>TED-talk style keynote with multiple camera angles</p>
                </div>
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, marginBottom: 24 }}>
                <div style={{ padding: 16, background: "rgba(255,255,255,0.03)", borderRadius: 12, border: "1px solid " + C.border }}>
                  <div style={{ fontSize: 10, color: C.textDim, marginBottom: 4, textTransform: "uppercase", letterSpacing: 1 }}>Avatar</div>
                  <div style={{ fontSize: 14, fontWeight: 600, color: avatar ? C.green : C.textMuted }}>{avatar || "Not selected"}</div>
                </div>
                <div style={{ padding: 16, background: "rgba(255,255,255,0.03)", borderRadius: 12, border: "1px solid " + C.border }}>
                  <div style={{ fontSize: 10, color: C.textDim, marginBottom: 4, textTransform: "uppercase", letterSpacing: 1 }}>Clips</div>
                  <div style={{ fontSize: 14, fontWeight: 600, color: C.text }}>
                    {expandedClips.length > 0 ? expandedClips.length : scenes.length} clips
                    {expandedClips.length > scenes.length && (
                      <span style={{ fontSize: 10, color: C.textDim, marginLeft: 6 }}>(split from {scenes.length} scenes)</span>
                    )}
                  </div>
                </div>
              </div>

              {/* Clips List (Podcast-style) */}
              <div style={{ marginBottom: 24 }}>
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
                  <div>
                    <div style={{ fontSize: 11, fontWeight: 700, color: C.textDim, textTransform: "uppercase", letterSpacing: 1 }}>
                      Video Generation
                    </div>
                    <p style={{ fontSize: 12, color: C.textFaint, margin: "4px 0 0" }}>
                      Generate {expandedClips.length || scenes.length} stage clips via Kling API
                    </p>
                  </div>
                  <div style={{ display: "flex", gap: 8 }}>
                    <Btn size="sm" variant="secondary" icon={<Eye size={12} />}
                      onClick={async () => {
                        const clipsToGen = (expandedClips.length > 0 ? expandedClips : scenes).slice(0, 3).map(c => c.clip_id || `scene_${String(c.scene_number).padStart(2, '0')}`);
                        setStageGeneratingScenes(prev => [...prev, ...clipsToGen]);
                        try {
                          const result = await api.startStageVSL({ scriptId, avatarId: avatar, hostAvatarId: hostAvatar, voiceId: selectedVoice, cameraAngles: stageCameraAngles, clipLimit: 3, creators });
                          const poll = setInterval(async () => {
                            const status = await api.getStageVSLStatus(result.job_id);
                            if (status.video_clips?.length > 0) {
                              setStageGeneratedClips(prev => {
                                const newClips = status.video_clips.filter(vc => !prev.find(p => p.clip_id === vc.clip_id));
                                return [...prev, ...newClips];
                              });
                            }
                            if (status.status === "complete" || status.status === "error") {
                              clearInterval(poll);
                              setStageGeneratingScenes(prev => prev.filter(s => !clipsToGen.includes(s)));
                              if (status.status === "error") alert(status.errors?.[0] || "Generation failed");
                            }
                          }, 3000);
                        } catch (e) { alert(e.message); setStageGeneratingScenes([]); }
                      }}
                      disabled={!avatar || stageGeneratingScenes.length > 0}
                      loading={stageGeneratingScenes.length > 0}
                    >
                      Test 3
                    </Btn>
                    <Btn size="sm" icon={<Zap size={12} />}
                      onClick={async () => {
                        const allClipIds = (expandedClips.length > 0 ? expandedClips : scenes).map(c => c.clip_id || `scene_${String(c.scene_number).padStart(2, '0')}`);
                        setStageGeneratingScenes(allClipIds);
                        try {
                          const result = await api.startStageVSL({ scriptId, avatarId: avatar, hostAvatarId: hostAvatar, voiceId: selectedVoice, cameraAngles: stageCameraAngles, creators });
                          const poll = setInterval(async () => {
                            const status = await api.getStageVSLStatus(result.job_id);
                            if (status.video_clips?.length > 0) {
                              setStageGeneratedClips(prev => {
                                const newClips = status.video_clips.filter(vc => !prev.find(p => p.clip_id === vc.clip_id));
                                return [...prev, ...newClips];
                              });
                            }
                            if (status.status === "complete" || status.status === "error") {
                              clearInterval(poll);
                              setStageGeneratingScenes([]);
                              if (status.status === "error") alert(status.errors?.[0] || "Generation failed");
                            }
                          }, 3000);
                        } catch (e) { alert(e.message); setStageGeneratingScenes([]); }
                      }}
                      disabled={!avatar || stageGeneratingScenes.length > 0}
                      loading={stageGeneratingScenes.length > 0}
                      style={{ background: "linear-gradient(135deg, #EC4899, #DB2777)" }}
                    >
                      Generate All
                    </Btn>
                  </div>
                </div>
                <div style={{ display: "flex", flexDirection: "column", gap: 10, maxHeight: 500, overflowY: "auto" }}>
                  {(expandedClips.length > 0 ? expandedClips : scenes).map((clip, i) => {
                    const sceneNum = clip.scene_number || i + 1;
                    const clipId = clip.clip_id || `scene_${String(sceneNum).padStart(2, '0')}`;
                    const angle = stageCameraAngles[i % stageCameraAngles.length] || "medium";

                    // Check if this clip has been generated or is generating
                    const generatedClip = stageGeneratedClips.find(c => c.clip_id === clipId);
                    const isGenerating = stageGeneratingScenes.includes(clipId);
                    const status = generatedClip ? "ready" : isGenerating ? "generating" : "pending";
                    const st = {
                      ready: { bg: "rgba(16,185,129,0.06)", border: C.greenBorder, color: C.green, label: "Ready" },
                      generating: { bg: "rgba(236,72,153,0.06)", border: "rgba(236,72,153,0.25)", color: "#EC4899", label: "Generating..." },
                      pending: { bg: "rgba(236,72,153,0.03)", border: "rgba(236,72,153,0.15)", color: C.textDim, label: "Pending" }
                    }[status];

                    return (
                      <div key={i} style={{
                        borderRadius: 14,
                        border: "1px solid " + st.border,
                        background: st.bg,
                        padding: 16,
                        display: "flex",
                        alignItems: "center",
                        gap: 16,
                      }}>
                        {/* Thumbnail */}
                        <div style={{
                          width: 56,
                          height: 96,
                          borderRadius: 10,
                          background: "rgba(0,0,0,0.4)",
                          border: "1px solid " + C.border,
                          display: "flex",
                          alignItems: "center",
                          justifyContent: "center",
                          flexShrink: 0,
                          position: "relative",
                          overflow: "hidden",
                        }}>
                          {status === "ready" ? (
                            <Play size={14} color="rgba(255,255,255,0.5)" />
                          ) : status === "generating" ? (
                            <div style={{ width: 18, height: 18, borderRadius: 9, border: "2px solid #EC4899", borderTopColor: "transparent", animation: "spin 1s linear infinite" }} />
                          ) : (
                            <Video size={14} color="rgba(255,255,255,0.1)" />
                          )}
                          {/* Angle indicator */}
                          <div style={{ position: "absolute", top: 4, left: 4, right: 4, padding: "2px 4px", background: "#EC4899", borderRadius: 4, fontSize: 8, fontWeight: 700, color: "#fff", textAlign: "center", textTransform: "capitalize" }}>
                            {angle}
                          </div>
                        </div>

                        {/* Clip info */}
                        <div style={{ flex: 1, minWidth: 0 }}>
                          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 4 }}>
                            <span style={{ fontSize: 12, fontWeight: 700, color: C.textMuted }}>Scene {clipId.replace('scene_', '').replace(/^0/, '')}</span>
                            <span style={{ fontSize: 10, fontWeight: 600, color: st.color }}>{st.label}</span>
                            {clip.duration_seconds && <Badge color="dim">{clip.duration_seconds}s</Badge>}
                          </div>
                          <p style={{ fontSize: 12, color: C.textDim, margin: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                            "{clip.dialogue}"
                          </p>
                          <div style={{ fontSize: 10, color: C.textFaint, marginTop: 6 }}>
                            {clip.speaker}{clip.emotion ? ` - ${clip.emotion}` : ""}
                          </div>
                        </div>

                        {/* Action buttons */}
                        <div style={{ display: "flex", gap: 6 }}>
                          {status === "ready" && (
                            <>
                              <Btn variant="secondary" size="sm" icon={<Eye size={12} />} onClick={() => generatedClip?.url && window.open(`http://localhost:8000${generatedClip.url}`, '_blank')}>View</Btn>
                              <Btn variant="secondary" size="sm" icon={<RefreshCw size={12} />} onClick={async () => {
                                console.log("[Stage VSL] Redo clicked for clip:", clipId, "avatar:", avatar, "sceneNum:", sceneNum);
                                setStageGeneratedClips(prev => prev.filter(c => c.clip_id !== clipId));
                                setStageGeneratingScenes(prev => [...prev, clipId]);
                                try {
                                  const result = await api.startStageVSL({ scriptId, avatarId: avatar, hostAvatarId: hostAvatar, voiceId: selectedVoice, cameraAngles: stageCameraAngles, sceneNumber: sceneNum, clipId, creators });
                                  console.log("[Stage VSL] Redo API result:", result);
                                  const poll = setInterval(async () => {
                                    console.log("[Stage VSL] Polling status for job:", result.job_id);
                                    const status = await api.getStageVSLStatus(result.job_id);
                                    console.log("[Stage VSL] Poll result:", status);
                                    if (status.video_clips?.length > 0) {
                                      console.log("[Stage VSL] Got video clips:", status.video_clips);
                                      setStageGeneratedClips(prev => [...prev.filter(c => c.clip_id !== clipId), ...status.video_clips]);
                                    }
                                    if (status.status === "complete" || status.status === "error") {
                                      console.log("[Stage VSL] Job complete/error, stopping poll");
                                      clearInterval(poll);
                                      setStageGeneratingScenes(prev => prev.filter(s => s !== clipId));
                                    }
                                  }, 3000);
                                } catch (e) { console.error(e); setStageGeneratingScenes(prev => prev.filter(s => s !== clipId)); }
                              }}>Redo</Btn>
                            </>
                          )}
                          {status === "pending" && (
                            <Btn variant="secondary" size="sm" icon={<Zap size={10} />}
                              onClick={async () => {
                                console.log("[Stage VSL] Generate button onClick fired!");
                                console.log("[Stage VSL] Generate clicked for clip:", clipId, "avatar:", avatar, "sceneNum:", sceneNum);
                                console.log("[Stage VSL] Current stageGeneratingScenes before update:", stageGeneratingScenes);
                                setStageGeneratingScenes(prev => {
                                  console.log("[Stage VSL] setStageGeneratingScenes called, prev:", prev, "adding:", clipId);
                                  return [...prev, clipId];
                                });
                                try {
                                  const result = await api.startStageVSL({ scriptId, avatarId: avatar, hostAvatarId: hostAvatar, voiceId: selectedVoice, cameraAngles: stageCameraAngles, sceneNumber: sceneNum, clipId, creators });
                                  console.log("[Stage VSL] API call result:", result);
                                  const poll = setInterval(async () => {
                                    const status = await api.getStageVSLStatus(result.job_id);
                                    if (status.video_clips?.length > 0) {
                                      setStageGeneratedClips(prev => [...prev, ...status.video_clips.filter(vc => !prev.find(p => p.clip_id === vc.clip_id))]);
                                    }
                                    if (status.status === "complete" || status.status === "error") {
                                      clearInterval(poll);
                                      setStageGeneratingScenes(prev => prev.filter(s => s !== clipId));
                                      if (status.status === "error") console.error(status.errors);
                                    }
                                  }, 3000);
                                } catch (e) { console.error(e); setStageGeneratingScenes(prev => prev.filter(s => s !== clipId)); }
                              }}
                              disabled={!avatar}
                            >Generate</Btn>
                          )}
                          {status === "generating" && (
                            <Btn variant="secondary" size="sm" icon={<Loader2 size={10} style={{ animation: "spin 1s linear infinite" }} />} disabled>Generating...</Btn>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {stageGeneratedClips.length > 0 && (
                <div style={{ marginTop: 16, padding: 12, background: "rgba(16,185,129,0.1)", borderRadius: 12, border: "1px solid rgba(16,185,129,0.2)" }}>
                  <div style={{ fontSize: 12, fontWeight: 600, color: C.green, marginBottom: 8 }}>
                    ✓ {stageGeneratedClips.length} clip{stageGeneratedClips.length > 1 ? 's' : ''} ready
                  </div>
                  <div style={{ display: "flex", gap: 8 }}>
                    <Btn size="sm" icon={<Download size={12} />} onClick={() => window.open(`http://localhost:8000/api/stage-vsl/download/${scriptId}`, '_blank')}>Download All</Btn>
                    <Btn size="sm" variant="secondary" onClick={() => setStageGeneratedClips([])}>Clear All</Btn>
                  </div>
                </div>
              )}

              {stageGeneratingScenes.length > 0 && (
                <div style={{ marginTop: 16, padding: 12, background: "rgba(236,72,153,0.1)", borderRadius: 12, border: "1px solid rgba(236,72,153,0.2)", display: "flex", alignItems: "center", gap: 12 }}>
                  <Loader2 size={16} style={{ animation: "spin 1s linear infinite" }} color="#EC4899" />
                  <div style={{ fontSize: 12, color: "#EC4899" }}>
                    Generating {stageGeneratingScenes.length} clip{stageGeneratingScenes.length > 1 ? 's' : ''}... ({stageGeneratingScenes.map(c => c.replace('scene_', '').replace(/^0/, '')).join(', ')})
                  </div>
                </div>
              )}

            </Card>

            <div style={{ fontSize: 11, color: C.textDim, textAlign: "center" }}>
              {stageGeneratedClips.length > 0
                ? "Your Stage VSL clips are ready! Review and redo any clips as needed."
                : "Stage VSL generates realistic TED-talk style video with multiple camera angles"}
            </div>
          </div>
        )}

        {/* Debate Step 2: Generate Debate Video */}
        {step === 2 && mode === "debate" && (
          <div>
            <Card style={{ marginBottom: 24 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
                <div style={{ width: 40, height: 40, borderRadius: 10, background: "linear-gradient(135deg, #EF4444, #DC2626)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                  <Mic size={20} color="#fff" />
                </div>
                <div>
                  <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700 }}>Generate Debate Ad</h3>
                  <p style={{ margin: 0, fontSize: 12, color: C.textMuted }}>Two speakers debating with live audience</p>
                </div>
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, marginBottom: 24 }}>
                <div style={{ padding: 16, background: "rgba(255,255,255,0.03)", borderRadius: 12, border: "1px solid " + C.border }}>
                  <div style={{ fontSize: 10, color: C.textDim, marginBottom: 4, textTransform: "uppercase", letterSpacing: 1 }}>Avatars</div>
                  <div style={{ fontSize: 14, fontWeight: 600, color: avatar && hostAvatar ? C.green : C.textMuted }}>
                    {avatar && hostAvatar ? "2 debaters ready" : "Select both avatars"}
                  </div>
                </div>
                <div style={{ padding: 16, background: "rgba(255,255,255,0.03)", borderRadius: 12, border: "1px solid " + C.border }}>
                  <div style={{ fontSize: 10, color: C.textDim, marginBottom: 4, textTransform: "uppercase", letterSpacing: 1 }}>Clips</div>
                  <div style={{ fontSize: 14, fontWeight: 600, color: C.text }}>
                    {expandedClips.length > 0 ? expandedClips.length : scenes.length} clips
                    {expandedClips.length > scenes.length && (
                      <span style={{ fontSize: 10, color: C.textDim, marginLeft: 6 }}>(split from {scenes.length} scenes)</span>
                    )}
                  </div>
                </div>
              </div>

              {/* Clips List (Podcast-style) */}
              <div style={{ marginBottom: 24 }}>
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
                  <div>
                    <div style={{ fontSize: 11, fontWeight: 700, color: C.textDim, textTransform: "uppercase", letterSpacing: 1 }}>
                      Video Generation
                    </div>
                    <p style={{ fontSize: 12, color: C.textFaint, margin: "4px 0 0" }}>
                      Generate {expandedClips.length || scenes.length} debate clips via Kling API
                    </p>
                  </div>
                  <div style={{ display: "flex", gap: 8 }}>
                    <Btn size="sm" variant="secondary" icon={<Eye size={12} />}
                      onClick={async () => {
                        const clipsToGen = (expandedClips.length > 0 ? expandedClips : scenes).slice(0, 3).map(c => c.clip_id || `scene_${String(c.scene_number).padStart(2, '0')}`);
                        setDebateGeneratingScenes(prev => [...prev, ...clipsToGen]);
                        try {
                          const result = await api.startDebateAd({ scriptId, avatarId: avatar, hostAvatarId: hostAvatar, voiceId: selectedVoice, clipLimit: 3 });
                          const poll = setInterval(async () => {
                            const status = await api.getDebateAdStatus(result.job_id);
                            if (status.video_clips?.length > 0) {
                              setDebateGeneratedClips(prev => {
                                const newClips = status.video_clips.filter(vc => !prev.find(p => p.clip_id === vc.clip_id));
                                return [...prev, ...newClips];
                              });
                            }
                            if (status.status === "complete" || status.status === "error") {
                              clearInterval(poll);
                              setDebateGeneratingScenes(prev => prev.filter(s => !clipsToGen.includes(s)));
                              if (status.status === "error") alert(status.errors?.[0] || "Generation failed");
                            }
                          }, 3000);
                        } catch (e) { alert(e.message); setDebateGeneratingScenes([]); }
                      }}
                      disabled={!avatar || !hostAvatar || debateGeneratingScenes.length > 0}
                      loading={debateGeneratingScenes.length > 0}
                    >
                      Test 3
                    </Btn>
                    <Btn size="sm" icon={<Zap size={12} />}
                      onClick={async () => {
                        const allClipIds = (expandedClips.length > 0 ? expandedClips : scenes).map(c => c.clip_id || `scene_${String(c.scene_number).padStart(2, '0')}`);
                        setDebateGeneratingScenes(allClipIds);
                        try {
                          const result = await api.startDebateAd({ scriptId, avatarId: avatar, hostAvatarId: hostAvatar, voiceId: selectedVoice });
                          const poll = setInterval(async () => {
                            const status = await api.getDebateAdStatus(result.job_id);
                            if (status.video_clips?.length > 0) {
                              setDebateGeneratedClips(prev => {
                                const newClips = status.video_clips.filter(vc => !prev.find(p => p.clip_id === vc.clip_id));
                                return [...prev, ...newClips];
                              });
                            }
                            if (status.status === "complete" || status.status === "error") {
                              clearInterval(poll);
                              setDebateGeneratingScenes([]);
                              if (status.status === "error") alert(status.errors?.[0] || "Generation failed");
                            }
                          }, 3000);
                        } catch (e) { alert(e.message); setDebateGeneratingScenes([]); }
                      }}
                      disabled={!avatar || !hostAvatar || debateGeneratingScenes.length > 0}
                      loading={debateGeneratingScenes.length > 0}
                    >
                      Generate All
                    </Btn>
                  </div>
                </div>
                <div style={{ display: "flex", flexDirection: "column", gap: 10, maxHeight: 500, overflowY: "auto" }}>
                  {(expandedClips.length > 0 ? expandedClips : scenes).map((clip, i) => {
                    const sceneNum = clip.scene_number || i + 1;
                    const clipId = clip.clip_id || `scene_${String(sceneNum).padStart(2, '0')}`;
                    const isHost = clip.speaker?.toLowerCase().includes("host") || clip.speaker === creators?.[1]?.name;
                    const bgColor = isHost ? "rgba(239,68,68,0.06)" : "rgba(16,185,129,0.06)";
                    const borderColor = isHost ? "rgba(239,68,68,0.25)" : "rgba(16,185,129,0.25)";
                    const accentColor = isHost ? "#EF4444" : "#10B981";

                    // Check if this clip has been generated or is generating - match by clip_id to distinguish 7a, 7b, 7c
                    const generatedClip = debateGeneratedClips.find(c => c.clip_id === clipId);
                    const isGenerating = debateGeneratingScenes.includes(clipId);
                    const status = generatedClip ? "ready" : isGenerating ? "generating" : "pending";
                    const st = {
                      ready: { bg: "rgba(16,185,129,0.06)", border: C.greenBorder, color: C.green, label: "Ready" },
                      generating: { bg: "rgba(245,158,11,0.06)", border: "rgba(245,158,11,0.25)", color: C.amber, label: "Generating..." },
                      pending: { bg: bgColor, border: borderColor, color: C.textDim, label: "Pending" }
                    }[status];

                    return (
                      <div key={i} style={{
                        borderRadius: 14,
                        border: "1px solid " + st.border,
                        background: st.bg,
                        padding: 16,
                        display: "flex",
                        alignItems: "center",
                        gap: 16,
                      }}>
                        {/* Thumbnail */}
                        <div style={{
                          width: 56,
                          height: 96,
                          borderRadius: 10,
                          background: "rgba(0,0,0,0.4)",
                          border: "1px solid " + C.border,
                          display: "flex",
                          alignItems: "center",
                          justifyContent: "center",
                          flexShrink: 0,
                          position: "relative",
                          overflow: "hidden",
                        }}>
                          {status === "ready" ? (
                            <Play size={14} color="rgba(255,255,255,0.5)" />
                          ) : status === "generating" ? (
                            <div style={{ width: 18, height: 18, borderRadius: 9, border: "2px solid " + C.amber, borderTopColor: "transparent", animation: "spin 1s linear infinite" }} />
                          ) : (
                            <Video size={14} color="rgba(255,255,255,0.1)" />
                          )}
                          {/* Role indicator */}
                          <div style={{ position: "absolute", top: 4, left: 4, right: 4, padding: "2px 4px", background: accentColor, borderRadius: 4, fontSize: 8, fontWeight: 700, color: "#fff", textAlign: "center", textTransform: "uppercase" }}>
                            {isHost ? "Host" : "Guest"}
                          </div>
                        </div>

                        {/* Clip info */}
                        <div style={{ flex: 1, minWidth: 0 }}>
                          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 4 }}>
                            <span style={{ fontSize: 12, fontWeight: 700, color: C.textMuted }}>Scene {clipId.replace('scene_', '').replace(/^0/, '')}</span>
                            <span style={{ fontSize: 10, fontWeight: 600, color: st.color }}>{st.label}</span>
                            {clip.duration_seconds && <Badge color="dim">{clip.duration_seconds}s</Badge>}
                          </div>
                          <p style={{ fontSize: 12, color: C.textDim, margin: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                            "{clip.dialogue}"
                          </p>
                          <div style={{ fontSize: 10, color: C.textFaint, marginTop: 6 }}>
                            {clip.speaker}{clip.emotion ? ` - ${clip.emotion}` : ""}
                          </div>
                        </div>

                        {/* Action buttons */}
                        <div style={{ display: "flex", gap: 6 }}>
                          {status === "ready" && (
                            <>
                              <Btn variant="secondary" size="sm" icon={<Eye size={12} />} onClick={() => generatedClip?.url && window.open(`http://localhost:8000${generatedClip.url}`, '_blank')}>View</Btn>
                              <Btn variant="secondary" size="sm" icon={<RefreshCw size={12} />} onClick={async () => {
                                setDebateGeneratedClips(prev => prev.filter(c => c.clip_id !== clipId));
                                setDebateGeneratingScenes(prev => [...prev, clipId]);
                                try {
                                  const result = await api.startDebateAd({ scriptId, avatarId: avatar, hostAvatarId: hostAvatar, voiceId: selectedVoice, sceneNumber: sceneNum, clipId });
                                  const poll = setInterval(async () => {
                                    const status = await api.getDebateAdStatus(result.job_id);
                                    if (status.video_clips?.length > 0) {
                                      setDebateGeneratedClips(prev => [...prev.filter(c => c.clip_id !== clipId), ...status.video_clips]);
                                    }
                                    if (status.status === "complete" || status.status === "error") {
                                      clearInterval(poll);
                                      setDebateGeneratingScenes(prev => prev.filter(s => s !== clipId));
                                    }
                                  }, 3000);
                                } catch (e) { console.error(e); setDebateGeneratingScenes(prev => prev.filter(s => s !== clipId)); }
                              }}>Redo</Btn>
                            </>
                          )}
                          {status === "pending" && (
                            <Btn variant="secondary" size="sm" icon={<Zap size={10} />}
                              onClick={async () => {
                                setDebateGeneratingScenes(prev => [...prev, clipId]);
                                try {
                                  const result = await api.startDebateAd({ scriptId, avatarId: avatar, hostAvatarId: hostAvatar, voiceId: selectedVoice, sceneNumber: sceneNum, clipId });
                                  const poll = setInterval(async () => {
                                    const status = await api.getDebateAdStatus(result.job_id);
                                    if (status.video_clips?.length > 0) {
                                      setDebateGeneratedClips(prev => [...prev, ...status.video_clips.filter(vc => !prev.find(p => p.clip_id === vc.clip_id))]);
                                    }
                                    if (status.status === "complete" || status.status === "error") {
                                      clearInterval(poll);
                                      setDebateGeneratingScenes(prev => prev.filter(s => s !== clipId));
                                      if (status.status === "error") console.error(status.errors);
                                    }
                                  }, 3000);
                                } catch (e) { console.error(e); setDebateGeneratingScenes(prev => prev.filter(s => s !== clipId)); }
                              }}
                              disabled={!avatar || !hostAvatar}
                            >Generate</Btn>
                          )}
                          {status === "generating" && (
                            <Btn variant="secondary" size="sm" icon={<Loader2 size={10} style={{ animation: "spin 1s linear infinite" }} />} disabled>Generating...</Btn>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {debateGeneratedClips.length > 0 && (
                <div style={{ marginTop: 16, padding: 12, background: "rgba(16,185,129,0.1)", borderRadius: 12, border: "1px solid rgba(16,185,129,0.2)" }}>
                  <div style={{ fontSize: 12, fontWeight: 600, color: C.green, marginBottom: 8 }}>
                    ✓ {debateGeneratedClips.length} clip{debateGeneratedClips.length > 1 ? 's' : ''} ready
                  </div>
                  <div style={{ display: "flex", gap: 8 }}>
                    <Btn size="sm" icon={<Download size={12} />} onClick={() => api.downloadDebateClips(scriptId)}>Download All</Btn>
                    <Btn size="sm" variant="secondary" onClick={() => setDebateGeneratedClips([])}>Clear All</Btn>
                  </div>
                </div>
              )}

              {debateGeneratingScenes.length > 0 && (
                <div style={{ marginTop: 16, padding: 12, background: "rgba(245,158,11,0.1)", borderRadius: 12, border: "1px solid rgba(245,158,11,0.2)", display: "flex", alignItems: "center", gap: 12 }}>
                  <Loader2 size={16} style={{ animation: "spin 1s linear infinite" }} color={C.amber} />
                  <div style={{ fontSize: 12, color: C.amber }}>
                    Generating {debateGeneratingScenes.length} clip{debateGeneratingScenes.length > 1 ? 's' : ''}... ({debateGeneratingScenes.map(c => c.replace('scene_', '').replace(/^0/, '')).join(', ')})
                  </div>
                </div>
              )}

            </Card>

            {/* Crowd Reaction Clips */}
            {crowdAvatars.length > 0 && (
              <Card style={{ marginTop: 16 }}>
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 16 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                    <div style={{ width: 40, height: 40, borderRadius: 10, background: "linear-gradient(135deg, #8B5CF6, #6D28D9)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                      <Users size={20} color="#fff" />
                    </div>
                    <div>
                      <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700 }}>Crowd Reactions</h3>
                      <p style={{ margin: 0, fontSize: 12, color: C.textMuted }}>
                        {selectedCrowdAvatars.length > 0 ? `${selectedCrowdAvatars.length} selected` : "Click to select avatars"}
                      </p>
                    </div>
                  </div>
                  {selectedCrowdAvatars.length > 0 && (
                    <Btn size="sm" icon={<Zap size={12} />}
                      disabled={generatingCrowd.length > 0}
                      loading={generatingCrowd.length > 0}
                      onClick={async () => {
                        for (const avatarId of selectedCrowdAvatars) {
                          const avatar = crowdAvatars.find(a => a.id === avatarId);
                          if (avatar) {
                            setGeneratingCrowd(prev => [...prev, avatar.id]);
                            try {
                              const result = await api.generateCrowdClip({ avatarId: avatar.id, scriptId, reactionType: avatar.reaction });
                              if (result.job_id) {
                                // Poll for completion
                                const poll = setInterval(async () => {
                                  try {
                                    const status = await api.getCrowdJobStatus(result.job_id);
                                    if (status.status === "complete") {
                                      clearInterval(poll);
                                      setCrowdClips(prev => [...prev, { clip_id: status.clip_id, url: status.url, name: status.clip_id }]);
                                      setGeneratingCrowd(prev => prev.filter(id => id !== avatar.id));
                                    } else if (status.status === "error") {
                                      clearInterval(poll);
                                      setGeneratingCrowd(prev => prev.filter(id => id !== avatar.id));
                                    }
                                  } catch (e) { console.error(e); }
                                }, 3000);
                              }
                            } catch (e) { console.error(e); setGeneratingCrowd(prev => prev.filter(id => id !== avatar.id)); }
                          }
                        }
                      }}
                    >
                      Generate {selectedCrowdAvatars.length} Clips
                    </Btn>
                  )}
                </div>

                <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 12, marginBottom: 16 }}>
                  {crowdAvatars.map((avatar, i) => {
                    const isSelected = selectedCrowdAvatars.includes(avatar.id);
                    return (
                      <div
                        key={i}
                        onClick={() => {
                          if (isSelected) {
                            setSelectedCrowdAvatars(prev => prev.filter(id => id !== avatar.id));
                          } else {
                            setSelectedCrowdAvatars(prev => [...prev, avatar.id]);
                          }
                        }}
                        style={{
                          position: "relative", borderRadius: 12, overflow: "hidden", cursor: "pointer",
                          border: isSelected ? "3px solid #8B5CF6" : "1px solid " + C.border,
                          background: "rgba(0,0,0,0.2)",
                          opacity: generatingCrowd.includes(avatar.id) ? 0.6 : 1,
                        }}
                      >
                        <img src={`http://localhost:8000${avatar.url}`} alt={avatar.reaction} style={{ width: "100%", aspectRatio: "1", objectFit: "cover" }} />
                        <div style={{ position: "absolute", bottom: 0, left: 0, right: 0, padding: 8, background: "linear-gradient(transparent, rgba(0,0,0,0.8))" }}>
                          <div style={{ fontSize: 10, fontWeight: 600, color: "#fff", textTransform: "capitalize" }}>{avatar.reaction}_{avatar.gender}</div>
                        </div>
                        {isSelected && (
                          <div style={{ position: "absolute", top: 8, right: 8, width: 24, height: 24, borderRadius: 12, background: "#8B5CF6", display: "flex", alignItems: "center", justifyContent: "center" }}>
                            <Check size={14} color="#fff" />
                          </div>
                        )}
                        {generatingCrowd.includes(avatar.id) && (
                          <div style={{ position: "absolute", inset: 0, background: "rgba(0,0,0,0.5)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                            <Loader2 size={24} color={C.amber} style={{ animation: "spin 1s linear infinite" }} />
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>

                {crowdClips.length > 0 && (
                  <div style={{ padding: 12, background: "rgba(139,92,246,0.1)", borderRadius: 12, border: "1px solid rgba(139,92,246,0.2)" }}>
                    <div style={{ fontSize: 12, fontWeight: 600, color: "#8B5CF6", marginBottom: 8 }}>
                      ✓ {crowdClips.length} crowd clip{crowdClips.length > 1 ? 's' : ''} ready
                    </div>
                    <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                      {crowdClips.map((clip, i) => (
                        <Btn key={i} size="sm" variant="secondary" icon={<Eye size={10} />} onClick={() => window.open(`http://localhost:8000${clip.url}`, '_blank')}>
                          {clip.name || clip.clip_id}
                        </Btn>
                      ))}
                    </div>
                  </div>
                )}
              </Card>
            )}

            <div style={{ fontSize: 11, color: C.textDim, textAlign: "center" }}>
              {debateStatus?.status === "complete"
                ? "Your Debate Ad is ready! Review the clips above."
                : "Debate Ad generates realistic podcast-debate style with live audience"}
            </div>
          </div>
        )}

        {/* Debate Step 3: Review */}
        {step === 3 && mode === "debate" && (
          <div>
            <Card style={{ marginBottom: 24 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
                <div style={{ width: 40, height: 40, borderRadius: 10, background: "linear-gradient(135deg, #10B981, #059669)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                  <Check size={20} color="#fff" />
                </div>
                <div>
                  <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700 }}>Review Debate Ad</h3>
                  <p style={{ margin: 0, fontSize: 12, color: C.textMuted }}>Your debate video is ready</p>
                </div>
              </div>

              {debateStatus?.video_clips?.length > 0 && (
                <div>
                  <div style={{ fontSize: 12, fontWeight: 600, color: C.text, marginBottom: 12 }}>All Generated Clips:</div>
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 12 }}>
                    {debateStatus.video_clips.map((clip, i) => (
                      <div key={i} style={{ padding: 8, background: "rgba(255,255,255,0.03)", borderRadius: 8 }}>
                        <video
                          src={`http://localhost:8000${clip.url}`}
                          controls
                          style={{ width: "100%", borderRadius: 8, background: "#000" }}
                        />
                        <div style={{ fontSize: 10, color: C.textDim, marginTop: 4 }}>{clip.clip_id} ({clip.speaker})</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </Card>
          </div>
        )}

        {/* Stage VSL Step 3: Review */}
        {step === 3 && mode === "stage" && (
          <div>
            <Card style={{ marginBottom: 24 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
                <div style={{ width: 40, height: 40, borderRadius: 10, background: "linear-gradient(135deg, #10B981, #059669)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                  <Check size={20} color="#fff" />
                </div>
                <div>
                  <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700 }}>Review Stage VSL</h3>
                  <p style={{ margin: 0, fontSize: 12, color: C.textMuted }}>Your TED-talk style video is ready</p>
                </div>
              </div>

              {stageStatus?.video_clips?.length > 0 && (
                <div>
                  <div style={{ fontSize: 12, fontWeight: 600, color: C.text, marginBottom: 12 }}>All Generated Clips:</div>
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 12 }}>
                    {stageStatus.video_clips.map((clip, i) => (
                      <div key={i} style={{ padding: 8, background: "rgba(255,255,255,0.03)", borderRadius: 8 }}>
                        <video
                          src={`http://localhost:8000${clip.url}`}
                          controls
                          style={{ width: "100%", borderRadius: 8, background: "#000" }}
                        />
                        <div style={{ fontSize: 10, color: C.textDim, marginTop: 4 }}>Scene {clip.scene} ({clip.angle})</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {stageStatus?.broll_clips?.length > 0 && (
                <div style={{ marginTop: 24 }}>
                  <div style={{ fontSize: 12, fontWeight: 600, color: C.text, marginBottom: 12 }}>B-roll Cutaways:</div>
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 12 }}>
                    {stageStatus.broll_clips.map((clip, i) => (
                      <div key={i} style={{ padding: 8, background: "rgba(255,255,255,0.03)", borderRadius: 8 }}>
                        <video
                          src={`http://localhost:8000${clip.url}`}
                          controls
                          style={{ width: "100%", borderRadius: 8, background: "#000" }}
                        />
                        <div style={{ fontSize: 10, color: C.textDim, marginTop: 4 }}>B-roll {i + 1}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <div style={{ marginTop: 24, padding: 16, background: "rgba(16,185,129,0.1)", borderRadius: 12, border: "1px solid rgba(16,185,129,0.2)" }}>
                <div style={{ fontSize: 12, color: "#10B981", marginBottom: 8 }}>Next Steps:</div>
                <div style={{ fontSize: 11, color: C.textMuted, lineHeight: 1.8 }}>
                  1. Download individual clips to your editing software<br />
                  2. Arrange with B-roll cutaways<br />
                  3. Add captions, music, and final touches
                </div>
              </div>
            </Card>
          </div>
        )}

        {/* Animated Step 3: B-roll */}
        {step === 3 && mode === "animated" && (
          <div>
            <Card style={{ marginBottom: 24 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
                <div style={{ width: 40, height: 40, borderRadius: 10, background: "linear-gradient(135deg, #10B981, #059669)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                  <ImageIcon size={20} color="#fff" />
                </div>
                <div>
                  <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700 }}>Generate B-roll</h3>
                  <p style={{ margin: 0, fontSize: 12, color: C.textMuted }}>Create background videos synced to dialogue timestamps</p>
                </div>
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, marginBottom: 24 }}>
                <div style={{ padding: 16, background: "rgba(255,255,255,0.03)", borderRadius: 12, border: "1px solid " + C.border }}>
                  <div style={{ fontSize: 10, color: C.textDim, marginBottom: 4, textTransform: "uppercase", letterSpacing: 1 }}>Avatar Video</div>
                  <div style={{ fontSize: 14, fontWeight: 600, color: heygenStatus?.video_url ? C.green : C.textMuted }}>
                    {heygenStatus?.video_url ? "Ready" : "Not generated"}
                  </div>
                </div>
                <div style={{ padding: 16, background: "rgba(255,255,255,0.03)", borderRadius: 12, border: "1px solid " + C.border }}>
                  <div style={{ fontSize: 10, color: C.textDim, marginBottom: 4, textTransform: "uppercase", letterSpacing: 1 }}>Scenes</div>
                  <div style={{ fontSize: 14, fontWeight: 600, color: C.text }}>{scenes.length} scenes</div>
                </div>
              </div>

              <div style={{ padding: 16, background: "rgba(16,185,129,0.1)", borderRadius: 12, border: "1px solid rgba(16,185,129,0.2)", marginBottom: 24 }}>
                <div style={{ fontSize: 12, color: "#34D399", marginBottom: 8 }}>This step will:</div>
                <div style={{ fontSize: 11, color: C.textMuted, lineHeight: 1.8 }}>
                  1. Extract word-level timestamps from avatar video (Whisper)<br />
                  2. Generate B-roll background for each scene<br />
                  3. Match B-roll content to visual direction<br />
                  4. Using Kling 3.0 for high quality video generation
                </div>
              </div>

              {!brollStatus && (
                <Btn
                  onClick={async () => {
                    try {
                      if (!heygenStatus?.video_url) {
                        alert("Please generate the HeyGen video first (Step 3)");
                        return;
                      }
                      setBrollPolling(true);
                      const result = await api.startBrollGeneration({
                        scriptId,
                        videoPath: heygenStatus.video_url,
                        provider: "kling",
                      });
                      setBrollJobId(result.job_id);
                      setBrollStatus({ status: "started", stage: "initializing" });

                      // Poll for status
                      const pollInterval = setInterval(async () => {
                        try {
                          const status = await api.getBrollGenerationStatus(result.job_id);
                          setBrollStatus(status);
                          if (status.status === "complete" || status.status === "error") {
                            clearInterval(pollInterval);
                            setBrollPolling(false);
                          }
                        } catch (e) {
                          console.error("Poll error:", e);
                        }
                      }, 5000); // Poll every 5 seconds (B-roll takes longer)
                    } catch (e) {
                      alert("Error: " + e.message);
                      setBrollPolling(false);
                    }
                  }}
                  disabled={!scriptId || !heygenStatus?.video_url || brollPolling}
                  loading={brollPolling}
                  icon={<Sparkles size={14} />}
                  style={{ width: "100%", background: "linear-gradient(135deg, #10B981, #059669)" }}
                >
                  Generate B-roll (~$5)
                </Btn>
              )}

              {brollStatus && (
                <div style={{ marginTop: 16 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 12 }}>
                    {brollPolling && <Loader2 size={14} style={{ animation: "spin 1s linear infinite" }} color="#10B981" />}
                    <span style={{ fontSize: 13, fontWeight: 600, color: brollStatus.status === "complete" ? C.green : "#10B981" }}>
                      {brollStatus.status === "complete" ? "Complete!" : brollStatus.stage || brollStatus.status}
                    </span>
                    {brollStatus.progress > 0 && (
                      <span style={{ fontSize: 11, color: C.textDim }}>({brollStatus.progress}%)</span>
                    )}
                  </div>

                  {brollStatus.broll_clips?.length > 0 && (
                    <div style={{ marginTop: 16 }}>
                      <div style={{ fontSize: 12, fontWeight: 600, color: C.text, marginBottom: 12 }}>
                        B-roll Clips ({brollStatus.broll_clips.filter(c => c.status === "completed" || c.status === "exists").length}/{brollStatus.broll_clips.length}):
                      </div>
                      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(200px, 1fr))", gap: 12 }}>
                        {brollStatus.broll_clips.filter(c => c.url).map((clip, i) => (
                          <div key={i} style={{ background: "rgba(0,0,0,0.2)", borderRadius: 8, overflow: "hidden" }}>
                            <video
                              src={`http://localhost:8000${clip.url}`}
                              style={{ width: "100%", aspectRatio: "9/16", objectFit: "cover" }}
                              muted
                              loop
                              onMouseEnter={(e) => e.target.play()}
                              onMouseLeave={(e) => { e.target.pause(); e.target.currentTime = 0; }}
                            />
                            <div style={{ padding: 8, fontSize: 10, color: C.textDim }}>{clip.clip_id}</div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {brollStatus.errors?.length > 0 && (
                    <Alert type="error">{brollStatus.errors[0]}</Alert>
                  )}
                </div>
              )}
            </Card>

            <div style={{ fontSize: 11, color: C.textDim, textAlign: "center" }}>
              {brollStatus?.status === "complete"
                ? "Review the B-roll clips, then continue to composite"
                : "After generation, review the B-roll before compositing"}
            </div>
          </div>
        )}

        {/* Animated Step 4: Composite */}
        {step === 4 && mode === "animated" && (
          <div>
            <Card style={{ marginBottom: 24 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
                <div style={{ width: 40, height: 40, borderRadius: 10, background: "linear-gradient(135deg, #F59E0B, #D97706)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                  <Layers size={20} color="#fff" />
                </div>
                <div>
                  <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700 }}>Composite & Finalize</h3>
                  <p style={{ margin: 0, fontSize: 12, color: C.textMuted }}>Combine avatar video with B-roll backgrounds</p>
                </div>
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, marginBottom: 24 }}>
                <div style={{ padding: 16, background: "rgba(255,255,255,0.03)", borderRadius: 12, border: "1px solid " + C.border }}>
                  <div style={{ fontSize: 10, color: C.textDim, marginBottom: 4, textTransform: "uppercase", letterSpacing: 1 }}>Avatar Video</div>
                  <div style={{ fontSize: 14, fontWeight: 600, color: heygenStatus?.video_url ? C.green : C.textMuted }}>
                    {heygenStatus?.video_url ? "Ready" : "Not generated"}
                  </div>
                </div>
                <div style={{ padding: 16, background: "rgba(255,255,255,0.03)", borderRadius: 12, border: "1px solid " + C.border }}>
                  <div style={{ fontSize: 10, color: C.textDim, marginBottom: 4, textTransform: "uppercase", letterSpacing: 1 }}>B-roll Clips</div>
                  <div style={{ fontSize: 14, fontWeight: 600, color: brollStatus?.broll_clips?.length > 0 ? C.green : C.textMuted }}>
                    {brollStatus?.broll_clips?.filter(c => c.status === "completed" || c.status === "exists").length || 0} clips ready
                  </div>
                </div>
              </div>

              <div style={{ padding: 16, background: "rgba(245,158,11,0.1)", borderRadius: 12, border: "1px solid rgba(245,158,11,0.2)", marginBottom: 24 }}>
                <div style={{ fontSize: 12, color: "#FBBF24", marginBottom: 8 }}>This step will:</div>
                <div style={{ fontSize: 11, color: C.textMuted, lineHeight: 1.8 }}>
                  1. Stitch B-roll clips into one background video<br />
                  2. Chroma key avatar (remove green screen)<br />
                  3. Composite avatar over B-roll background<br />
                  4. Output final video ready for review
                </div>
              </div>

              {!compositeStatus && (
                <Btn
                  onClick={async () => {
                    try {
                      if (!heygenStatus?.video_url) {
                        alert("Please generate the HeyGen video first (Step 3)");
                        return;
                      }
                      if (!brollStatus?.broll_clips?.length) {
                        alert("Please generate B-roll first (Step 4)");
                        return;
                      }
                      setCompositePolling(true);
                      const result = await api.startComposite({
                        scriptId,
                        heygenVideoPath: heygenStatus.video_url,
                        brollClips: brollStatus.broll_clips.filter(c => c.status === "completed" || c.status === "exists"),
                      });
                      setCompositeJobId(result.job_id);
                      setCompositeStatus({ status: "started", stage: "initializing" });

                      // Poll for status
                      const pollInterval = setInterval(async () => {
                        try {
                          const status = await api.getCompositeStatus(result.job_id);
                          setCompositeStatus(status);
                          if (status.status === "complete" || status.status === "error") {
                            clearInterval(pollInterval);
                            setCompositePolling(false);
                          }
                        } catch (e) {
                          console.error("Poll error:", e);
                        }
                      }, 2000);
                    } catch (e) {
                      alert("Error: " + e.message);
                      setCompositePolling(false);
                    }
                  }}
                  disabled={!scriptId || !heygenStatus?.video_url || !brollStatus?.broll_clips?.length || compositePolling}
                  loading={compositePolling}
                  icon={<Layers size={14} />}
                  style={{ width: "100%", background: "linear-gradient(135deg, #F59E0B, #D97706)" }}
                >
                  Composite Video
                </Btn>
              )}

              {compositeStatus && (
                <div style={{ marginTop: 16 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 12 }}>
                    {compositePolling && <Loader2 size={14} style={{ animation: "spin 1s linear infinite" }} color="#F59E0B" />}
                    <span style={{ fontSize: 13, fontWeight: 600, color: compositeStatus.status === "complete" ? C.green : "#F59E0B" }}>
                      {compositeStatus.status === "complete" ? "Complete!" : compositeStatus.stage || compositeStatus.status}
                    </span>
                    {compositeStatus.progress > 0 && (
                      <span style={{ fontSize: 11, color: C.textDim }}>({compositeStatus.progress}%)</span>
                    )}
                  </div>

                  {compositeStatus.video_url && (
                    <div style={{ marginTop: 16 }}>
                      <div style={{ fontSize: 12, fontWeight: 600, color: C.text, marginBottom: 8 }}>Final Composited Video:</div>
                      <video
                        src={`http://localhost:8000${compositeStatus.video_url}`}
                        controls
                        style={{ width: "100%", borderRadius: 12, background: "#000" }}
                      />
                      <a
                        href={`http://localhost:8000${compositeStatus.video_url}`}
                        download
                        style={{ display: "inline-flex", alignItems: "center", gap: 6, marginTop: 12, color: C.amber, fontSize: 13, textDecoration: "none" }}
                      >
                        <Download size={14} /> Download Video
                      </a>
                    </div>
                  )}

                  {compositeStatus.errors?.length > 0 && (
                    <Alert type="error">{compositeStatus.errors[0]}</Alert>
                  )}
                </div>
              )}
            </Card>

            <div style={{ fontSize: 11, color: C.textDim, textAlign: "center" }}>
              {compositeStatus?.status === "complete"
                ? "Your animated ad is ready! Download and review the final video."
                : "After compositing, download and review the final video"}
            </div>
          </div>
        )}
        {step === 3 && mode === "real" && <S5Stitch scenes={scenes} clips={clips} expandedClips={expandedClips} onStitchClips={handleStitchClips} stitchingClips={stitchingClips} stitchProgress={stitchProgress} stitchedVideo={stitchedVideo} onTrimComplete={handleTrimComplete} trimmedVideo={trimmedVideo} onCaptionComplete={handleCaptionComplete} captionedVideo={captionedVideo} voices={voices} onVoiceConvert={handleVoiceConvert} convertingVoice={convertingVoice} voiceConvertedVideo={voiceConvertedVideo} onSpeedUp={handleSpeedUp} speedingUp={speedingUp} speedUpVideo={speedUpVideo} />}
        {step === 4 && mode === "real" && <S6 scriptId={scriptId} stitchedVideo={stitchedVideo} trimmedVideo={trimmedVideo} captionedVideo={captionedVideo} onCaptionComplete={handleCaptionComplete} onFinalVideo={handleFinalVideo} finalVideo={finalVideo} onUploadVideo={handleUploadVideo} uploadingVideo={uploadingVideo} scenes={scenes} />}

        {/* Navigation buttons */}
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginTop: 48, paddingTop: 24, borderTop: "1px solid " + C.border }}>
          <Btn variant="ghost" size="md" onClick={() => setStep(Math.max(0, step - 1))} icon={<ChevronLeft size={14} />} disabled={step === 0}>Back</Btn>
          <span style={{ fontSize: 10, color: C.textFaint }}>{step + 1} / {steps.length}</span>
          <Btn size="md" onClick={() => setStep(Math.min(steps.length - 1, step + 1))} disabled={!canNext() || step === steps.length - 1}>{step === steps.length - 1 ? "Done" : "Continue"} <ChevronRight size={14} /></Btn>
        </div>
        </>
        )}
      </main>
    </div>
  );
}
