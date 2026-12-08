let tok = "", currentConvId = null, targetFile = "all";

function resetChatUI() {
  currentConvId = null;
  document.getElementById("msgs").innerHTML = `
    <div style="max-width:760px;margin:40px auto;text-align:center;">
      <h2 style="font-size:20px;margin-bottom:8px;">Comment puis-je vous aider aujourd'hui ?</h2>
      <p style="color:#94a3b8;font-size:13px;margin-bottom:24px;">Interrogez les bases documentaires autorisées de SOLUTECH ou choisissez une analyse rapide :</p>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;text-align:left;">
        <button onclick="lancerSuggestion('Quel est l\\'objectif principal du projet décrit dans nos documents ?')" style="background:#1e293b;border:1px solid #334155;padding:14px;border-radius:10px;color:#f8fafc;cursor:pointer;font-size:13px;">
          <b>🎯 Objectif du projet</b><br><span style="color:#94a3b8;font-size:11px;">Synthétiser la vision et les enjeux clés</span>
        </button>
        <button onclick="lancerSuggestion('Quelles sont les règles de sécurité et de confidentialité des données ?')" style="background:#1e293b;border:1px solid #334155;padding:14px;border-radius:10px;color:#f8fafc;cursor:pointer;font-size:13px;">
          <b>🔒 Sécurité & Conformité</b><br><span style="color:#94a3b8;font-size:11px;">Vérifier la politique de protection des données</span>
        </button>
        <button onclick="lancerSuggestion('Quelle est l\\'architecture technique et la base vectorielle retenue ?')" style="background:#1e293b;border:1px solid #334155;padding:14px;border-radius:10px;color:#f8fafc;cursor:pointer;font-size:13px;">
          <b>⚙️ Architecture Technique</b><br><span style="color:#94a3b8;font-size:11px;">Détails du moteur IA, RAG et infrastructure</span>
        </button>
        <button onclick="lancerSuggestion('Quelles sont les étapes et le planning de déploiement prévus ?')" style="background:#1e293b;border:1px solid #334155;padding:14px;border-radius:10px;color:#f8fafc;cursor:pointer;font-size:13px;">
          <b>📅 Feuille de route</b><br><span style="color:#94a3b8;font-size:11px;">Consulter les phases de mise en production</span>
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
    alert("Impossible de joindre le serveur.");
  }
};

async function supprimerDoc(id, nom) {
  if (!confirm(`Supprimer définitivement "${nom}" de la base vectorielle ?`)) return;
  const r = await fetch(`/api/v1/documents/${id}`, { method: "DELETE", headers: { "Authorization": "Bearer " + tok } });
  if (r.ok) {
    if (targetFile === nom) targetFile = "all";
    chargerDonnees();
  } else {
    const d = await r.json();
    alert(d.detail || "Erreur de suppression");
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
      return `<div class="doc-item" style="border:${actif ? '1px solid #3b82f6' : '1px solid transparent'};align-items:center;">
        <span onclick="ciblerDoc('${d.filename}')" style="cursor:pointer;flex:1;overflow:hidden;text-overflow:ellipsis;" title="Cliquer pour filtrer uniquement sur ce fichier">${actif ? '🎯 ' : ''}${d.filename.slice(0, 18)}</span>
        <span class="tag-dept" style="margin-right:4px;">${d.department}</span>
        <button onclick="supprimerDoc(${d.id}, '${d.filename}')" style="background:none;border:none;color:#ef4444;cursor:pointer;font-size:11px;" title="Supprimer">✕</button>
      </div>`;
    }).join("");
  }
  const rc = await fetch("/api/v1/conversations", { headers: { "Authorization": "Bearer " + tok } });
  if (rc.ok) {
    const convs = await rc.json();
    document.getElementById("conv-list").innerHTML = convs.map(c => `<div class="list-item ${c.id === currentConvId ? 'active' : ''}" onclick="chargerConv(${c.id})">💬 ${c.title}</div>`).join("");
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
  document.getElementById("audit-body").innerHTML = logs.map(l => `<tr><td>${l.created_at}</td><td><b>${l.username}</b></td><td>${l.action}</td><td>${l.details}</td></tr>`).join("");
}

document.getElementById("btn-new").onclick = () => { switchTab("chat"); resetChatUI(); chargerDonnees(); };
document.getElementById("btn-up").onclick = () => document.getElementById("fin").click();

document.getElementById("fin").onchange = async () => {
  const f = document.getElementById("fin"), st = document.getElementById("ustatus");
  if (!f.files.length) return;
  const fd = new FormData();
  fd.append("file", f.files[0]);
  fd.append("department", document.getElementById("dsel").value);
  st.style.color = "#94a3b8";
  st.innerText = "⏳ Indexation Qdrant + SQL...";
  const r = await fetch("/api/v1/documents/upload", { method: "POST", headers: { "Authorization": "Bearer " + tok }, body: fd });
  const d = await r.json();
  st.style.color = r.ok ? "#10b981" : "#ef4444";
  st.innerText = r.ok ? `✅ ${d.fichier} (${d.segments_indexes} seg.)` : `❌ ${d.detail}`;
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
    sh = `<div class="srcs"><b>Sources vérifiées (cliquer pour inspecter l'extrait) :</b><br>` + srcs.map(s => {
      const extraitSafe = (s.extrait || "").replace(/"/g, "&quot;");
      return `<details style="margin-top:6px;background:#0b1120;border:1px solid #334155;border-radius:6px;padding:6px 10px;">
        <summary style="cursor:pointer;list-style:none;">📄 <b>${s.filename}</b> (${s.department}) • <span style="color:#10b981;font-weight:700;">${Math.round(s.score * 100)}%</span></summary>
        <div style="margin-top:6px;color:#94a3b8;font-size:11px;line-height:1.4;border-top:1px solid #1f2937;padding-top:6px;">"${extraitSafe}"</div>
      </details>`;
    }).join("") + "</div>";
  }
  m.innerHTML = `<div class="av ${role}">${role === "ai" ? "IA" : "VOUS"}</div><div class="body">${txt}${sh}</div>`;
  c.appendChild(m);
  c.scrollTop = c.scrollHeight;
}

async function send() {
  const i = document.getElementById("qin"), b = document.getElementById("sbtn"), q = i.value.trim();
  if (!q) return;
  add("user", q);
  i.value = ""; b.disabled = true; b.innerText = "...";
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
