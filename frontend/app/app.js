let tok = "", currentConvId = null, targetFile = "all";

function resetChatUI() {
  currentConvId = null;
  document.getElementById("msgs").innerHTML = `
    <div style="max-width:740px;margin:48px auto;text-align:center;">
      <div style="display:inline-block;background:#eff6ff;color:#1d4ed8;font-size:12px;font-weight:600;padding:4px 12px;border-radius:20px;margin-bottom:12px;">SOLUTECH AI • BASE DE CONNAISSANCES</div>
      <h2 style="font-size:22px;font-weight:700;color:#0f172a;margin-bottom:8px;">Comment puis-je vous assister ?</h2>
      <p style="color:#475569;font-size:14px;margin-bottom:28px;">Interrogez les documents autorisés de votre service ou lancez une analyse rapide :</p>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;text-align:left;">
        <button onclick="lancerSuggestion('Quel est l\\'objectif principal du projet décrit dans nos documents ?')" style="background:#ffffff;border:1px solid #e2e8f0;padding:16px;border-radius:12px;color:#0f172a;cursor:pointer;box-shadow:0 1px 2px rgba(0,0,0,0.04);">
          <div style="font-weight:600;font-size:13px;margin-bottom:4px;">Synthèse des objectifs</div>
          <div style="color:#64748b;font-size:12px;">Identifier la vision et les enjeux stratégiques</div>
        </button>
        <button onclick="lancerSuggestion('Quelles sont les règles de sécurité et de confidentialité des données ?')" style="background:#ffffff;border:1px solid #e2e8f0;padding:16px;border-radius:12px;color:#0f172a;cursor:pointer;box-shadow:0 1px 2px rgba(0,0,0,0.04);">
          <div style="font-weight:600;font-size:13px;margin-bottom:4px;">Sécurité & Conformité</div>
          <div style="color:#64748b;font-size:12px;">Vérifier les politiques de protection des données</div>
        </button>
        <button onclick="lancerSuggestion('Quelle est l\\'architecture technique et la base vectorielle retenue ?')" style="background:#ffffff;border:1px solid #e2e8f0;padding:16px;border-radius:12px;color:#0f172a;cursor:pointer;box-shadow:0 1px 2px rgba(0,0,0,0.04);">
          <div style="font-weight:600;font-size:13px;margin-bottom:4px;">Architecture Technique</div>
          <div style="color:#64748b;font-size:12px;">Consulter les choix d'infrastructure et moteurs IA</div>
        </button>
        <button onclick="lancerSuggestion('Quelles sont les étapes et le planning de déploiement prévus ?')" style="background:#ffffff;border:1px solid #e2e8f0;padding:16px;border-radius:12px;color:#0f172a;cursor:pointer;box-shadow:0 1px 2px rgba(0,0,0,0.04);">
          <div style="font-weight:600;font-size:13px;margin-bottom:4px;">Feuille de route</div>
          <div style="color:#64748b;font-size:12px;">Visualiser les phases de mise en production</div>
        </button>
      </div>
    </div>
  `;
}

function lancerSuggestion(texte) {
  document.getElementById("msgs").innerHTML = "";
  document.getElementById("qin").value = texte;
  send();
}

document.getElementById("btn-login").onclick = async () => {
  tok = document.getElementById("usel").value;
  try {
    const r = await fetch("/api/v1/me", { headers: { "Authorization": "Bearer " + tok } });
    if (!r.ok) return alert("Erreur d'authentification");
    const u = await r.json();
    document.getElementById("uname").innerText = u.username;
    document.getElementById("urole").innerText = u.role;
    document.getElementById("tab-audit").style.display = u.departments.includes("all") ? "inline-block" : "none";
    document.getElementById("login").style.display = "none";
    resetChatUI();
    chargerDonnees();
  } catch (e) {
    alert("Serveur backend inaccessible.");
  }
};

async function supprimerDoc(id, nom) {
  if (!confirm(`Supprimer définitivement "${nom}" de la base documentaire ?`)) return;
  const r = await fetch(`/api/v1/documents/${id}`, { method: "DELETE", headers: { "Authorization": "Bearer " + tok } });
  if (r.ok) {
    if (targetFile === nom) targetFile = "all";
    chargerDonnees();
  } else {
    const d = await r.json();
    alert(d.detail || "Suppression refusée");
  }
}

function ciblerDoc(nom) {
  targetFile = (targetFile === nom) ? "all" : nom;
  chargerDonnees();
}

async function chargerDonnees() {
  const rd = await fetch("/api/v1/documents", { headers: { "Authorization": "Bearer " + tok } });
  if (rd.ok) {
    const docs = await rd.json();
    document.getElementById("doc-count").innerText = docs.length;
    document.getElementById("doc-list").innerHTML = docs.map(d => {
      const actif = targetFile === d.filename;
      return `<div class="doc-item" style="border:${actif ? '1px solid #1d4ed8' : '1px solid #e2e8f0'};">
        <span onclick="ciblerDoc('${d.filename}')" style="cursor:pointer;flex:1;overflow:hidden;text-overflow:ellipsis;font-weight:${actif ? '600' : '400'};color:${actif ? '#1d4ed8' : '#334155'};" title="Cliquer pour filtrer sur ce document">${d.filename.slice(0, 18)}</span>
        <span class="tag-dept" style="margin-right:6px;">${d.department}</span>
        <button onclick="supprimerDoc(${d.id}, '${d.filename}')" style="background:none;border:none;color:#94a3b8;cursor:pointer;font-size:12px;" title="Supprimer">✕</button>
      </div>`;
    }).join("");
  }
  const rc = await fetch("/api/v1/conversations", { headers: { "Authorization": "Bearer " + tok } });
  if (rc.ok) {
    const convs = await rc.json();
    document.getElementById("conv-list").innerHTML = convs.map(c => `<div class="list-item ${c.id === currentConvId ? 'active' : ''}" onclick="chargerConv(${c.id})">${c.title}</div>`).join("");
  }
}

async function chargerConv(id) {
  switchTab("chat");
  currentConvId = id;
  const r = await fetch(`/api/v1/conversations/${id}/messages`, { headers: { "Authorization": "Bearer " + tok } });
  const msgs = await r.json();
  document.getElementById("msgs").innerHTML = "";
  msgs.forEach(m => {
    const srcs = m.sources_json ? JSON.parse(m.sources_json) : [];
    add(m.role === "user" ? "user" : "ai", m.content, srcs);
  });
  chargerDonnees();
}

function switchTab(t) {
  document.getElementById("tab-chat").classList.toggle("active", t === "chat");
  document.getElementById("tab-audit").classList.toggle("active", t === "audit");
  document.getElementById("msgs").style.display = t === "chat" ? "flex" : "none";
  document.getElementById("input-bar").style.display = t === "chat" ? "block" : "none";
  document.getElementById("audit-view").style.display = t === "audit" ? "block" : "none";
  if (t === "audit") chargerAudit();
}

async function chargerAudit() {
  const r = await fetch("/api/v1/admin/audit", { headers: { "Authorization": "Bearer " + tok } });
  if (!r.ok) return;
  const logs = await r.json();
  document.getElementById("audit-body").innerHTML = logs.map(l => `<tr><td style="color:#64748b;">${l.created_at}</td><td><b>${l.username}</b></td><td><span class="tag-dept">${l.action}</span></td><td>${l.details}</td></tr>`).join("");
}

document.getElementById("btn-new").onclick = () => { switchTab("chat"); resetChatUI(); chargerDonnees(); };
document.getElementById("btn-up").onclick = () => document.getElementById("fin").click();

document.getElementById("fin").onchange = async () => {
  const f = document.getElementById("fin"), st = document.getElementById("ustatus");
  if (!f.files.length) return;
  const fd = new FormData();
  fd.append("file", f.files[0]);
  fd.append("department", document.getElementById("dsel").value);
  st.style.color = "#475569";
  st.innerText = "Indexation vectorielle en cours...";
  const r = await fetch("/api/v1/documents/upload", { method: "POST", headers: { "Authorization": "Bearer " + tok }, body: fd });
  const d = await r.json();
  st.style.color = r.ok ? "#059669" : "#dc2626";
  st.innerText = r.ok ? `Indexé : ${d.fichier} (${d.segments_indexes} seg.)` : `Refusé : ${d.detail}`;
  f.value = "";
  chargerDonnees();
};

function add(role, txt, srcs = []) {
  const c = document.getElementById("msgs");
  if (currentConvId === null && c.querySelector("h2")) c.innerHTML = "";
  const m = document.createElement("div");
  m.className = "msg " + role;
  let sh = "";
  if (srcs && srcs.length) {
    sh = `<div class="srcs"><div class="srcs-label">Sources internes vérifiées (cliquer pour inspecter)</div>` + srcs.map(s => {
      const extraitSafe = (s.extrait || "").replace(/"/g, "&quot;");
      return `<details style="margin-top:6px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:8px 12px;">
        <summary style="cursor:pointer;list-style:none;display:flex;justify-content:space-between;align-items:center;">
          <span><b>${s.filename}</b> <span style="color:#64748b;">(${s.department})</span></span>
          <span style="color:#059669;font-weight:600;font-size:11px;">Pertinence : ${Math.round(s.score * 100)}%</span>
        </summary>
        <div style="margin-top:8px;color:#475569;font-size:12px;line-height:1.5;border-top:1px solid #e2e8f0;padding-top:8px;">"${extraitSafe}"</div>
      </details>`;
    }).join("") + "</div>";
  }
  m.innerHTML = `<div class="av ${role}">${role === "ai" ? "AI" : "MOI"}</div><div class="body">${txt}${sh}</div>`;
  c.appendChild(m);
  c.scrollTop = c.scrollHeight;
}

async function send() {
  const i = document.getElementById("qin"), b = document.getElementById("sbtn"), q = i.value.trim();
  if (!q) return;
  add("user", q);
  i.value = ""; b.disabled = true; b.innerText = "Analyse...";
  const r = await fetch("/api/v1/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json", "Authorization": "Bearer " + tok },
    body: JSON.stringify({
      question: q,
      conversation_id: currentConvId,
      persona: document.getElementById("persona-sel").value,
      target_filename: targetFile,

top_k: 4
})
});
const d = await r.json();
if (r.ok) {
currentConvId = d.conversation_id;
add("ai", d.reponse, d.sources || []);
chargerDonnees();
} else {
add("ai", "Erreur : " + d.detail);
}
b.disabled = false; b.innerText = "Envoyer";
}
document.getElementById("sbtn").onclick = send;
document.getElementById("qin").onkeypress = (e) => { if (e.key === "Enter") send(); };
