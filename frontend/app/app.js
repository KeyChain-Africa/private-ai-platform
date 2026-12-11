let tok = "";
let currentConvId = null;
let targetFile = "all";

async function login() {
  tok = document.getElementById("usel").value;
  try {
    const r = await fetch("/api/v1/me", {
      headers: { "Authorization": "Bearer " + tok }
    });
    if (!r.ok) {
      alert("Erreur serveur : " + r.status);
      return;
    }
    const u = await r.json();
    document.getElementById("uname").innerText = u.username;
    document.getElementById("urole").innerText = u.role;
    document.getElementById("btn-audit").style.display = u.departments.includes("all") ? "inline-flex" : "none";
    document.getElementById("login").style.display = "none";
    resetChatUI();
    chargerDonnees();
  } catch (e) {
    alert("Erreur de connexion au backend.");
  }
}

function ouvrirDrawer(type) {
  fermerDrawers();
  document.getElementById("drawer-" + type).style.display = "flex";
  if (type === "audit") chargerAudit();
}

function fermerDrawers() {
  document.getElementById("drawer-docs").style.display = "none";
  document.getElementById("drawer-audit").style.display = "none";
}

function resetChatUI() {
  currentConvId = null;
  document.getElementById("msgs").innerHTML = `
    <div style="max-width:680px;margin:auto;text-align:center;padding:20px;">
      <h2 style="font-size:22px;font-weight:700;margin-bottom:8px;">Bonjour, comment puis-je vous aider ?</h2>
      <p style="color:#64748b;font-size:14px;margin-bottom:28px;">Posez une question sur vos documents internes ou choisissez une analyse rapide.</p>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;text-align:left;">
        <button onclick="lancerSuggestion('Quel est l\\'objectif principal du projet décrit dans nos documents ?')" style="background:#f8fafc;border:1px solid #e2e8f0;padding:14px 16px;border-radius:12px;cursor:pointer;">
          <div style="font-weight:600;font-size:13px;color:#0f172a;margin-bottom:3px;">Objectifs du projet</div>
          <div style="font-size:12px;color:#64748b;">Résumer la vision et les enjeux clés</div>
        </button>
        <button onclick="lancerSuggestion('Quelles sont les règles de sécurité et confidentialité des données ?')" style="background:#f8fafc;border:1px solid #e2e8f0;padding:14px 16px;border-radius:12px;cursor:pointer;">
          <div style="font-weight:600;font-size:13px;color:#0f172a;margin-bottom:3px;">Sécurité & Conformité</div>
          <div style="font-size:12px;color:#64748b;">Vérifier la protection des données</div>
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

function ciblerDoc(nom) {
  targetFile = (targetFile === nom) ? "all" : nom;
  const badge = document.getElementById("target-badge");
  if (targetFile === "all") {
    badge.style.display = "none";
  } else {
    document.getElementById("target-name").innerText = "Cible : " + targetFile.slice(0, 20);
    badge.style.display = "inline-flex";
  }
  chargerDonnees();
}

async function supprimerDoc(id, nom) {
  if (!confirm("Supprimer " + nom + " ?")) return;
  const r = await fetch("/api/v1/documents/" + id, {
    method: "DELETE",
    headers: { "Authorization": "Bearer " + tok }
  });
  if (r.ok) {
    if (targetFile === nom) ciblerDoc("all");
    else chargerDonnees();
  }
}

async function chargerDonnees() {
  const rd = await fetch("/api/v1/documents", { headers: { "Authorization": "Bearer " + tok } });
  if (rd.ok) {
    const docs = await rd.json();
    document.getElementById("doc-count").innerText = docs.length;
    document.getElementById("doc-list").innerHTML = docs.length ? docs.map(d => {
      const actif = targetFile === d.filename;
      return `<div class="drow" style="border-color:${actif ? '#1d4ed8' : '#e2e8f0'};">
        <div onclick="ciblerDoc('${d.filename}');fermerDrawers();" style="cursor:pointer;flex:1;">
          <b>${d.filename}</b><br><span style="font-size:11px;color:#64748b;">${d.chunks_count} segments</span>
        </div>
        <span class="dpill" style="margin-right:8px;">${d.department}</span>
        <button onclick="supprimerDoc(${d.id}, '${d.filename}')" style="background:none;border:none;color:#94a3b8;cursor:pointer;">×</button>
      </div>`;
    }).join("") : '<p style="font-size:12px;color:#94a3b8;">Aucun document indexé.</p>';
  }

  const rc = await fetch("/api/v1/conversations", { headers: { "Authorization": "Bearer " + tok } });
  if (rc.ok) {
    const convs = await rc.json();
    document.getElementById("conv-list").innerHTML = convs.map(c => `<div class="citem ${c.id === currentConvId ? 'active' : ''}" onclick="chargerConv(${c.id})">${c.title}</div>`).join("");
  }
}

async function chargerConv(id) {
  currentConvId = id;
  const r = await fetch("/api/v1/conversations/" + id + "/messages", { headers: { "Authorization": "Bearer " + tok } });
  const msgs = await r.json();
  document.getElementById("msgs").innerHTML = "";
  msgs.forEach(m => {
    const srcs = m.sources_json ? JSON.parse(m.sources_json) : [];
    add(m.role === "user" ? "user" : "ai", m.content, srcs);
  });
  chargerDonnees();
}

async function chargerAudit() {
  const r = await fetch("/api/v1/admin/audit", { headers: { "Authorization": "Bearer " + tok } });
  if (!r.ok) return;
  const logs = await r.json();
  document.getElementById("audit-list").innerHTML = logs.map(l => `
    <div style="padding:10px 0;border-bottom:1px solid #e2e8f0;font-size:12px;">
      <b>${l.username}</b> <span style="color:#94a3b8;">(${l.created_at})</span><br>
      <span class="dpill">${l.action}</span> ${l.details}
    </div>
  `).join("");
}

function add(role, txt, srcs) {
  if (!srcs) srcs = [];
  const c = document.getElementById("msgs");
  if (currentConvId === null && c.querySelector("h2")) c.innerHTML = "";
  const m = document.createElement("div");
  m.className = "msg " + role;
  let sh = "";
  if (srcs.length > 0) {
    sh = '<div style="margin-top:12px;padding-top:10px;border-top:1px solid #e2e8f0;"><div style="font-size:11px;font-weight:600;color:#94a3b8;margin-bottom:6px;">Sources vérifiées</div>' +
      srcs.map(s => `<div style="margin-top:5px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:7px 10px;font-size:12px;"><b>${s.filename}</b> (${s.department}) — <span style="color:#059669;font-weight:600;">${Math.round(s.score * 100)}%</span></div>`).join("") + '</div>';
  }
  m.innerHTML = `<div class="av ${role}">${role === "ai" ? "AI" : "MOI"}</div><div class="mbody">${txt}${sh}</div>`;
  c.appendChild(m);
  c.scrollTop = c.scrollHeight;
}

async function send() {
  const i = document.getElementById("qin");
  const b = document.getElementById("sbtn");
  const q = i.value.trim();
  if (!q) return;
  add("user", q);
  i.value = "";
  b.disabled = true;
  b.innerText = "...";

  const c = document.getElementById("msgs");
  const loader = document.createElement("div");
  loader.className = "msg ai";
  loader.innerHTML = '<div class="av ai">AI</div><div class="mbody" style="color:#94a3b8;">Analyse des documents en cours...</div>';
  c.appendChild(loader);
  c.scrollTop = c.scrollHeight;

  try {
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
    loader.remove();
    if (r.ok) {
      currentConvId = d.conversation_id;
      add("ai", d.reponse, d.sources || []);
      chargerDonnees();
    } else {
      add("ai", "Erreur : " + d.detail);
    }
  } catch (e) {
    loader.remove();
    add("ai", "Erreur réseau.");
  }
  b.disabled = false;
  b.innerText = "Envoyer";
}

window.onload = function() {
  document.getElementById("btn-login").onclick = login;
  document.getElementById("btn-new").onclick = function() { resetChatUI(); chargerDonnees(); };
  document.getElementById("sbtn").onclick = send;
  document.getElementById("qin").onkeypress = function(e) { if (e.key === "Enter") send(); };
  document.getElementById("fin").onchange = async function() {
    const f = document.getElementById("fin");
    const st = document.getElementById("ustatus");
    if (!f.files.length) return;
    const fd = new FormData();
    fd.append("file", f.files[0]);
    fd.append("department", document.getElementById("dsel").value);
    st.style.color = "#475569";
    st.innerText = "Indexation en cours...";
    const r = await fetch("/api/v1/documents/upload", {
      method: "POST",
      headers: { "Authorization": "Bearer " + tok },
      body: fd
    });
    const d = await r.json();
    st.style.color = r.ok ? "#059669" : "#dc2626";
    st.innerText = r.ok ? "Indexé : " + d.segments_indexes + " segments." : "Erreur : " + d.detail;
    f.value = "";
    chargerDonnees();
  };
};
