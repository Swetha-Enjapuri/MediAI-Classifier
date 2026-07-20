/* MediAI — app.js */

const API = "";
let currentUser  = null;
let modelReady   = false;
let lastResult   = null;
let recData      = {};
let extractedVals= {};
let isListening  = false;
let recognition  = null;

// ── Toast ─────────────────────────────────────────────────────────────────────
function toast(msg, type="info") {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.style.background = type==="error"?"#EF4444":type==="success"?"#10B981":"#1E293B";
  el.classList.add("show");
  setTimeout(()=>el.classList.remove("show"), 3000);
}

// ── Auth tabs ─────────────────────────────────────────────────────────────────
function switchAuthTab(tab) {
  document.getElementById("tab-login-btn").classList.toggle("active", tab==="login");
  document.getElementById("tab-reg-btn").classList.toggle("active", tab==="register");
  document.getElementById("login-tab").classList.toggle("hidden", tab!=="login");
  document.getElementById("register-tab").classList.toggle("hidden", tab!=="register");
  if(document.getElementById("forgot-tab")) document.getElementById("forgot-tab").classList.toggle("hidden", tab!=="forgot");
  if(document.getElementById("reset-tab")) document.getElementById("reset-tab").classList.toggle("hidden", tab!=="reset");
}

// ── Login ─────────────────────────────────────────────────────────────────────
async function doLogin() {
  const email = document.getElementById("li-email").value.trim();
  const pwd   = document.getElementById("li-pwd").value;
  if (!email||!pwd) { toast("Please fill all fields.","error"); return; }
  const r = await fetch(`${API}/api/login`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email,password:pwd})});
  const d = await r.json();
  if (d.ok) { currentUser = d.user; showApp(); toast("Welcome back, "+currentUser.name+"!","success"); }
  else { document.getElementById("li-error").classList.remove("hidden"); }
}

// ── Register ──────────────────────────────────────────────────────────────────
async function doRegister() {
  const name=document.getElementById("r-name").value.trim();
  const age=document.getElementById("r-age").value;
  const email=document.getElementById("r-email").value.trim();
  const gender=document.getElementById("r-gender").value;
  const pwd=document.getElementById("r-pwd").value;
  const ec_name=document.getElementById("r-ecname").value.trim();
  const ec_email=document.getElementById("r-ecemail").value.trim();
  const gmail=document.getElementById("r-gmail").value.trim();
  const apppass=document.getElementById("r-apppass").value;
  const errEl=document.getElementById("r-error"), okEl=document.getElementById("r-success");
  errEl.classList.add("hidden"); okEl.classList.add("hidden");
  if (!name||!email||!pwd||!ec_name||!ec_email) { errEl.textContent="Please fill all fields."; errEl.classList.remove("hidden"); return; }
  const r=await fetch(`${API}/api/register`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({name,age,email,gender,password:pwd,ec_name,ec_email,gmail,apppass})});
  const d=await r.json();
  if (d.ok) { okEl.textContent=d.msg+" Please sign in."; okEl.classList.remove("hidden"); switchAuthTab("login"); }
  else { errEl.textContent=d.msg; errEl.classList.remove("hidden"); }
}

// ── Password Reset ────────────────────────────────────────────────────────────
async function doForgotPassword() {
  const email = document.getElementById("fp-email").value.trim();
  const msgEl = document.getElementById("fp-msg");
  if (!email) { msgEl.className="alert alert-danger"; msgEl.textContent="Please enter your email."; msgEl.classList.remove("hidden"); return; }
  
  msgEl.className="alert alert-info"; msgEl.textContent="Sending..."; msgEl.classList.remove("hidden");
  const r = await fetch(`${API}/api/forgot-password`, {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({email})});
  const d = await r.json();
  
  msgEl.className="alert " + (d.ok ? "alert-success" : "alert-danger");
  msgEl.textContent = d.msg;
}

let currentResetToken = null;
async function doResetPassword() {
  const pwd = document.getElementById("rp-pwd").value;
  const msgEl = document.getElementById("rp-msg");
  if (!pwd) { msgEl.className="alert alert-danger"; msgEl.textContent="Please enter a new password."; msgEl.classList.remove("hidden"); return; }
  
  msgEl.className="alert alert-info"; msgEl.textContent="Resetting..."; msgEl.classList.remove("hidden");
  const r = await fetch(`${API}/api/reset-password`, {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({token:currentResetToken, password:pwd})});
  const d = await r.json();
  
  msgEl.className="alert " + (d.ok ? "alert-success" : "alert-danger");
  msgEl.textContent = d.msg;
  if(d.ok) { setTimeout(() => switchAuthTab('login'), 2000); }
}

// ── On Load ───────────────────────────────────────────────────────────────────
window.addEventListener('DOMContentLoaded', () => {
  const urlParams = new URLSearchParams(window.location.search);
  const token = urlParams.get('reset_token');
  if (token) {
    currentResetToken = token;
    switchAuthTab('reset');
    window.history.replaceState({}, document.title, window.location.pathname);
  }
});

// ── Show app ──────────────────────────────────────────────────────────────────
function showApp() {
  document.getElementById("auth-page").classList.add("hidden");
  document.getElementById("main-app").classList.remove("hidden");
  document.getElementById("sb-name").textContent  = currentUser.name;
  document.getElementById("sb-email").textContent = currentUser.email;
  document.getElementById("dash-name").textContent = currentUser.name.split(" ")[0];
  if (currentUser.emergency_contact_name) {
    document.getElementById("em-contact-name").textContent  = currentUser.emergency_contact_name;
    document.getElementById("em-contact-email").textContent = currentUser.emergency_contact_email;
  }
  navigate("dashboard");
  pollModelStatus();
}

// ── Logout ────────────────────────────────────────────────────────────────────
async function doLogout() {
  await fetch(`${API}/api/logout`,{method:"POST"});
  currentUser=null; modelReady=false; lastResult=null;
  document.getElementById("main-app").classList.add("hidden");
  document.getElementById("auth-page").classList.remove("hidden");
}

// ── Navigation ────────────────────────────────────────────────────────────────
function navigate(page) {
  document.querySelectorAll(".page").forEach(p=>{ p.classList.add("hidden"); p.classList.remove("active"); });
  document.querySelectorAll(".nav-item").forEach(n=>n.classList.toggle("active",n.dataset.page===page));
  const el=document.getElementById("page-"+page);
  if (el) { el.classList.remove("hidden"); el.classList.add("active"); el.style.animation="none"; el.offsetHeight; el.style.animation="fadeUp .35s ease"; }
  if (page==="history") loadHistory();
}

// ── Poll model status ─────────────────────────────────────────────────────────
async function pollModelStatus() {
  const pill    = document.getElementById("model-status");
  const statusT = document.getElementById("status-text");
  const loadingMsg = document.getElementById("pred-loading");
  const check = async () => {
    try {
      const r = await fetch(`${API}/api/status`);
      const d = await r.json();
      if (d.ready) {
        modelReady = true;
        pill.className  = "model-status-pill ready";
        statusT.textContent = "Models ready";
        if (loadingMsg) loadingMsg.classList.add("hidden");
      } else { setTimeout(check, 2000); }
    } catch { setTimeout(check, 3000); }
  };
  check();
}

// ══════════════════════════════════════════════════════════════════════════════
// DIAGNOSIS
// ══════════════════════════════════════════════════════════════════════════════
async function runPrediction() {
  if (!modelReady) { toast("Models still loading, please wait...","error"); return; }
  const btn = document.getElementById("predict-btn");
  btn.disabled=true; btn.innerHTML='<span class="loader"></span> Analyzing...';
  const patient = {
    Pregnancies:             +document.getElementById("f-preg").value,
    Glucose:                 +document.getElementById("f-glu").value,
    BloodPressure:           +document.getElementById("f-bp").value,
    SkinThickness:           +document.getElementById("f-skin").value,
    Insulin:                 +document.getElementById("f-ins").value,
    BMI:                     +document.getElementById("f-bmi").value,
    DiabetesPedigreeFunction:+document.getElementById("f-dpf").value,
    Age:                     +document.getElementById("f-age").value,
    user_id: currentUser?.id,
  };
  const r = await fetch(`${API}/api/predict`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(patient)});
  const d = await r.json();
  btn.disabled=false; btn.textContent="Analyze & Predict";
  if (!d.ok) { toast(d.msg,"error"); return; }
  lastResult = { result:d.result, patient };
  renderResult(d.result);
}

function prefillForm(vals) {
  const map = { Pregnancies:"f-preg", Glucose:"f-glu", BloodPressure:"f-bp",
    SkinThickness:"f-skin", Insulin:"f-ins", BMI:"f-bmi",
    DiabetesPedigreeFunction:"f-dpf", Age:"f-age" };
  for (const [key,id] of Object.entries(map)) {
    if (vals[key] !== undefined) document.getElementById(id).value = vals[key];
  }
}

function renderResult(r) {
  document.getElementById("pred-results").classList.remove("hidden");
  const isDiabetic = r.consensus === "Diabetic";
  const cv = document.getElementById("rc-consensus");
  cv.textContent = r.consensus;
  cv.className   = "result-big " + (isDiabetic ? "diabetic" : "non-diabetic");
  document.getElementById("rc-conf").textContent = r.confidence + "%";
  const badgeCls = {"High":"badge-high","Medium":"badge-medium","Low":"badge-low"}[r.risk_level]||"badge-primary";
  document.getElementById("rc-risk-badge").innerHTML =
    '<span class="badge '+badgeCls+'" style="font-size:.9rem;padding:6px 16px">'+r.risk_level+' Risk</span>';
  document.getElementById("rc-probas").innerHTML =
    Object.entries(r.probas).map(([m,v])=>
      '<div class="prob-row"><span>'+m+'</span><b>'+v+'%</b></div>').join("");
  // XAI
  document.getElementById("xai-factors").innerHTML = r.top_factors.map(f=>
    '<div class="factor-item"><div class="factor-header"><span class="factor-name">'+f.direction+' '+f.feature+'</span>'+
    '<span class="factor-pct">'+f.impact+'% contribution</span></div>'+
    '<div class="factor-bar-bg"><div class="factor-bar-fg" style="width:'+Math.min(f.impact*1.8,100)+'%"></div></div></div>').join("");
  recData = r.recommendations;
  switchRecTab("diet");
  const alertSec = document.getElementById("alert-section");
  if (r.risk_level === "High") alertSec.classList.remove("hidden");
  else alertSec.classList.add("hidden");
  document.getElementById("pred-results").scrollIntoView({behavior:"smooth",block:"start"});
}

function switchRecTab(tab) {
  document.querySelectorAll(".rec-tab").forEach(t=>t.classList.toggle("active",t.getAttribute("onclick").includes("'"+tab+"'")));
  const items = recData[tab] || [];
  document.getElementById("rec-content").innerHTML = items.length
    ? "<ul>"+items.map(i=>"<li>"+i+"</li>").join("")+"</ul>"
    : '<p class="text-muted text-sm">No recommendations for this category.</p>';
}

// ── Send alert ────────────────────────────────────────────────────────────────
async function sendAlert() {
  if (!lastResult) return;
  if (!currentUser.gmail) { toast("Gmail not configured. Set it up in your profile.","error"); return; }
  const r   = lastResult.result;
  const btn = document.querySelector("#alert-section .btn-danger");
  btn.disabled=true; btn.innerHTML='<span class="loader"></span> Sending...';
  const res = await fetch(`${API}/api/send_alert`,{
    method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({
      sender_email:currentUser.gmail,
      sender_password:currentUser.apppass,
      ec_email:currentUser.emergency_contact_email,
      ec_name:currentUser.emergency_contact_name,
      patient_name:currentUser.name,
      risk_level:r.risk_level, confidence:r.confidence,
      top_factors:r.top_factors, recommendations:r.recommendations,
    })
  });
  const d = await res.json();
  btn.disabled=false; btn.textContent="Send Alert to Emergency Contact Now";
  document.getElementById("alert-result").innerHTML =
    '<div class="alert '+(d.ok?"alert-success":"alert-danger")+'">'+d.msg+'</div>';
}

// ══════════════════════════════════════════════════════════════════════════════
// UPLOAD REPORT
// ══════════════════════════════════════════════════════════════════════════════
function handleDrop(e) {
  e.preventDefault();
  document.getElementById("dropzone").classList.remove("drag-over");
  const file = e.dataTransfer.files[0];
  if (file) processFile(file);
}
function handleFileSelect(e) {
  const file = e.target.files[0];
  if (file) processFile(file);
}

async function processFile(file) {
  const statusEl = document.getElementById("upload-status");
  statusEl.classList.remove("hidden");
  statusEl.innerHTML = '<div class="alert alert-info"><span class="loader"></span> Processing <b>'+file.name+'</b>...</div>';
  const formData = new FormData();
  formData.append("file", file);
  const r = await fetch(`${API}/api/upload-report`,{method:"POST",body:formData});
  const d = await r.json();
  if (!d.ok) { statusEl.innerHTML = '<div class="alert alert-danger">'+d.msg+'</div>'; return; }
  statusEl.classList.add("hidden");
  extractedVals = d.extracted || {};
  document.getElementById("upload-step2").classList.remove("hidden");
  document.getElementById("extract-msg").textContent = d.msg + " (File: "+file.name+")";
  if (d.preview_image) {
    document.getElementById("preview-image").src = d.preview_image;
    document.getElementById("preview-image-wrap").classList.remove("hidden");
  }
  const fieldMeta = {
    Glucose:["Glucose (mg/dL)"], BMI:["BMI"], BloodPressure:["Blood Pressure"],
    Insulin:["Insulin"], Age:["Age"], Pregnancies:["Pregnancies"],
    SkinThickness:["Skin Thickness"], DiabetesPedigreeFunction:["Diabetes Pedigree"],
  };
  document.getElementById("extract-grid").innerHTML = Object.entries(fieldMeta).map(([key,[label]])=>
    '<div class="form-group"><label class="form-label">'+label+(extractedVals[key]!==undefined?" (found)":"")+'</label>'+
    '<input type="number" step="any" class="form-input" id="ex-'+key+'" value="'+(extractedVals[key]!==undefined?extractedVals[key]:"")+'" placeholder="Not found"></div>').join("");
}

function useExtractedValues() {
  const fields = ["Glucose","BMI","BloodPressure","Insulin","Age","Pregnancies","SkinThickness","DiabetesPedigreeFunction"];
  const vals = {};
  fields.forEach(k=>{
    const v = document.getElementById("ex-"+k)?.value;
    if (v) vals[k] = parseFloat(v);
  });
  prefillForm(vals);
  navigate("predictor");
  toast("Values loaded! Review and click Analyze & Predict.","success");
}

function resetUpload() {
  document.getElementById("upload-step2").classList.add("hidden");
  document.getElementById("upload-status").classList.add("hidden");
  document.getElementById("report-file").value="";
  extractedVals = {};
}

// ══════════════════════════════════════════════════════════════════════════════
// EMERGENCY (Voice + Text)
// ══════════════════════════════════════════════════════════════════════════════
function toggleMic() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { toast("Voice not supported. Use Chrome.","error"); return; }
  if (isListening) { recognition.stop(); return; }
  recognition = new SR();
  recognition.lang = "en-US";
  recognition.interimResults = true;
  recognition.continuous = false;
  const btn=document.getElementById("mic-btn"), label=document.getElementById("mic-label"),
        status=document.getElementById("mic-status"), textArea=document.getElementById("em-text");
  recognition.onstart = () => { isListening=true; btn.classList.add("listening"); label.textContent="Listening..."; status.textContent="Speak now - describe your symptoms"; };
  recognition.onresult = (e) => { let t=""; for(let i=e.resultIndex;i<e.results.length;i++) t+=e.results[i][0].transcript; textArea.value=t; status.textContent='Heard: "'+t.substring(0,60)+'..."'; };
  recognition.onend = () => { isListening=false; btn.classList.remove("listening"); label.textContent="Tap to speak"; status.textContent="Done - review text and click Get Emergency Guidance."; };
  recognition.onerror = (e) => { isListening=false; btn.classList.remove("listening"); label.textContent="Tap to speak"; status.textContent="Error: "+e.error+". Try again or type manually."; };
  recognition.start();
}

async function analyzeEmergency() {
  const text = document.getElementById("em-text").value.trim();
  if (!text) { toast("Please describe your symptoms first.","error"); return; }
  const r = await fetch(`${API}/api/emergency-analyze`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({text})});
  const d = await r.json();
  const panel=document.getElementById("em-guidance-panel"), banner=document.getElementById("em-severity-banner"),
        sevIcon=document.getElementById("em-sev-icon"), sevLabel=document.getElementById("em-sev-label"),
        list=document.getElementById("em-guidance-list");
  panel.classList.remove("hidden");
  const colorMap = {
    "CRITICAL":["sev-critical","!!","CRITICAL - Call Emergency Services Now!"],
    "High":["sev-high","!","High Severity - Go to Hospital Immediately"],
    "Medium":["sev-medium","!","Medium - Monitor and Contact Doctor"],
    "Low":["sev-low","OK","Low - Monitor and Rest"],
  };
  const [cls, icon, label] = colorMap[d.severity] || colorMap["Low"];
  banner.className = "em-severity-banner " + cls;
  sevIcon.textContent  = icon;
  sevLabel.textContent = label;
  list.innerHTML = d.guidance.map(g=>"<li>"+g+"</li>").join("");
  panel.scrollIntoView({behavior:"smooth",block:"start"});
}

async function sendEmergencyAlert() {
  if (!currentUser.gmail) { toast("Gmail not configured. Set it up in your profile.","error"); return; }
  const resultEl=document.getElementById("em-alert-result");
  const btn = document.querySelector("#em-guidance-panel .btn-danger");
  btn.disabled=true; btn.innerHTML='<span class="loader"></span> Sending...';
  const r = await fetch(`${API}/api/send_alert`,{
    method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({
      sender_email:currentUser.gmail, sender_password:currentUser.apppass,
      ec_email:currentUser.emergency_contact_email,
      ec_name:currentUser.emergency_contact_name,
      patient_name:currentUser.name,
      risk_level:"High", confidence:99,
      top_factors:[], recommendations:{doctor:["Emergency situation - seek medical help immediately."]}
    })
  });
  const d = await r.json();
  btn.disabled=false; btn.textContent="Alert My Emergency Contact Now";
  resultEl.innerHTML = '<div class="alert '+(d.ok?"alert-success":"alert-danger")+'">'+d.msg+'</div>';
}

// ══════════════════════════════════════════════════════════════════════════════
// NEARBY HOSPITALS
// ══════════════════════════════════════════════════════════════════════════════
function detectLocation() {
  const statusEl = document.getElementById("location-status");
  const btn = document.getElementById("locate-btn");
  if (!navigator.geolocation) {
    statusEl.className = "alert alert-danger";
    statusEl.textContent = "Geolocation is not supported by your browser.";
    return;
  }
  btn.disabled = true;
  btn.innerHTML = '<span class="loader"></span> Detecting...';
  statusEl.className = "alert alert-info";
  statusEl.textContent = "Detecting your location...";

  navigator.geolocation.getCurrentPosition(
    (pos) => {
      const lat = pos.coords.latitude.toFixed(6);
      const lng = pos.coords.longitude.toFixed(6);
      btn.disabled = false;
      btn.textContent = "Detect My Location";
      statusEl.className = "alert alert-success";
      statusEl.textContent = "Location detected successfully!";
      document.getElementById("location-info").classList.remove("hidden");
      document.getElementById("loc-coords").textContent = lat + ", " + lng;
      showHospitals(lat, lng);
    },
    (err) => {
      btn.disabled = false;
      btn.textContent = "Detect My Location";
      statusEl.className = "alert alert-danger";
      statusEl.textContent = "Could not detect location: " + err.message + ". Please allow location access.";
    },
    { enableHighAccuracy: true, timeout: 10000 }
  );
}

function showHospitals(lat, lng) {
  document.getElementById("hospital-results").classList.remove("hidden");
  const mapsSearchUrl = "https://www.google.com/maps/search/hospitals+near+me/@"+lat+","+lng+",14z";
  document.getElementById("maps-link").href = mapsSearchUrl;

  // Embed Google Maps
  const embedUrl = "https://www.google.com/maps/embed/v1/search?key=AIzaSyBFw0Qbyq9zTFTd-tUY6dZWTgaQzuU17R8&q=hospitals+near+"+lat+","+lng+"&zoom=13";
  document.getElementById("hospital-map").src = embedUrl;

  // Show suggested hospitals with Google Maps links
  const hospitals = [
    { name: "Nearest Government Hospital", desc: "Public hospital with emergency services" },
    { name: "Nearest Multi-Specialty Hospital", desc: "Private hospital with advanced diagnostics" },
    { name: "Nearest Primary Health Center", desc: "Basic healthcare and first-aid services" },
    { name: "Nearest Diabetology Center", desc: "Specialized diabetes treatment center" },
  ];

  document.getElementById("hospital-list").innerHTML = hospitals.map(h => {
    const dirUrl = "https://www.google.com/maps/search/"+encodeURIComponent(h.name)+"+near+me/@"+lat+","+lng+",14z";
    return '<div class="hospital-card" onclick="window.open(\''+dirUrl+'\',\'_blank\')">'+
      '<div class="hospital-card-icon">&#127973;</div>'+
      '<div style="flex:1"><div class="hospital-card-name">'+h.name+'</div>'+
      '<div class="hospital-card-addr">'+h.desc+'</div>'+
      '<a class="hospital-link" href="'+dirUrl+'" target="_blank" onclick="event.stopPropagation()">Get Directions &rarr;</a></div></div>';
  }).join("");
}

// ══════════════════════════════════════════════════════════════════════════════
// HISTORY
// ══════════════════════════════════════════════════════════════════════════════
async function loadHistory() {
  if (!currentUser) return;
  const r    = await fetch(`${API}/api/history/${currentUser.id}`);
  const data = await r.json();
  const container = document.getElementById("history-content");
  if (!data.records||!data.records.length) {
    container.innerHTML='<div class="alert alert-info">No predictions yet. Use <b>Diagnosis</b> or <b>Upload Report</b> to get started.</div>';
    return;
  }
  const ri={High:"!!",Medium:"!",Low:"OK"};
  container.innerHTML='<p class="text-muted text-sm mb-16">Total: <b>'+data.records.length+'</b> diagnoses</p>'
    +data.records.map((rec,i)=>{
      const bc={"High":"badge-high","Medium":"badge-medium","Low":"badge-low"}[rec.risk_level]||"badge-primary";
      const factors=(rec.top_factors||[]).slice(0,3).map(f=>"<li>"+f.direction+" <b>"+f.feature+"</b> - "+f.impact+"%</li>").join("");
      return '<div class="history-item" onclick="toggleHistory('+i+')">'+
        '<div class="history-header"><div style="display:flex;align-items:center;gap:10px">'+
        '<div><div style="font-weight:600;font-size:.9rem">'+rec.consensus+' <span class="badge '+bc+'">'+rec.risk_level+' Risk</span></div>'+
        '<div class="history-date">'+rec.timestamp+' | '+rec.confidence+'% confidence</div></div></div>'+
        '<div style="color:var(--text-muted)" id="ha-'+i+'">&#9656;</div></div>'+
        '<div class="history-body" id="hb-'+i+'">'+
        '<div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;font-size:.83rem">'+
        '<div><b style="color:var(--text-muted);font-size:.72rem;text-transform:uppercase">Top Factors</b>'+
        '<ul style="list-style:none;margin-top:6px;line-height:1.9">'+factors+'</ul></div>'+
        '<div><b style="color:var(--text-muted);font-size:.72rem;text-transform:uppercase">Model Probabilities</b>'+
        '<div style="margin-top:6px;line-height:2">DT: <b>'+(rec.dt_prob*100).toFixed(1)+'%</b> | RF: <b>'+(rec.rf_prob*100).toFixed(1)+'%</b> | SVM: <b>'+(rec.svm_prob*100).toFixed(1)+'%</b></div></div>'+
        '</div></div></div>';
    }).join("");
}

function toggleHistory(i) {
  const body  = document.getElementById("hb-"+i);
  const arrow = document.getElementById("ha-"+i);
  const item  = body.parentElement;
  const open  = item.classList.toggle("open");
  body.style.display  = open ? "block" : "none";
  arrow.innerHTML     = open ? "&#9662;" : "&#9656;";
}
