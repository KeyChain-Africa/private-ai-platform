let tok = "", currentConvId = null, targetFile = "all";

async function login() {
  const user = document.getElementById("login-user").value.trim();
  const pass = document.getElementById("login-pass").value;
  const errDiv = document.getElementById("login-err");
  errDiv.innerText = "";

  if (!user || !pass) {
    errDiv.innerText = "Veuillez saisir votre identifiant et votre mot de passe.";
    return;
  }

  currentConvId = null;
  targetFile = "all";
  document.getElementById("target-badge").style.display = "none";
  document.getElementById("doc-list").innerHTML = "";
  document.getElementById("conv-list").innerHTML = "";
  document.getElementById("doc-count").innerText = "0";
  fermerDrawers();

  try {
    const r = await fetch("/api/v1/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: user, password: pass })
    });
    const data = await r.json();
    if (!r.ok) {
      errDiv.innerText = data.detail || "Identifiants invalides.";
      return;
    }
    tok = data.access_token;
    const u = data.user;
    document.getElementById("uname").innerText = u.username;
    document.getElementById("urole").innerText = u.role;
    const isAdm = u.departments.includes("all");
    document.getElementById("btn-audit").style.display = isAdm ? "inline-flex" : "none";
    document.getElementById("btn-users").style.display = isAdm ? "inline-flex" : "none";
    document.getElementById("login-pass").value = "";
    document.getElementById("login").style.display = "none";
    resetChatUI();
    chargerDonnees();
  } catch (e) {
    errDiv.innerText = "Impossible de joindre le serveur SUNIA.";
  }
}

function ouvrirDrawer(type) {
  fermerDrawers();
  document.getElementById("drawer-" + type).style.display = "flex";
  if (type === "audit") chargerAudit();
  if (type === "users") chargerUsers();
}

function fermerDrawers() {
  document.getElementById("drawer-docs").style.display = "none";
  document.getElementById("drawer-audit").style.display = "none";
  document.getElementById("drawer-users").style.display = "none";
}

function resetChatUI() {
  currentConvId = null;
  document.getElementById("msgs").innerHTML = `
    <div style="max-width:700px;margin:auto;text-align:center;padding:24px;">
      <div style="width:48px;height:48px;background:linear-gradient(135deg,#dc2626,#991b1b);color:#fff;border-radius:14px;display:inline-flex;align-items:center;justify-content:center;font-weight:800;font-size:22px;margin-bottom:16px">S</div>
      <h2 style="font-size:24px;font-weight:700;margin-bottom:8px;color:#0f172a">Bienvenue sur SUNIA</h2>
      <p style="color:#475569;font-size:14px;margin-bottom:28px">Posez une question sur vos documents internes ou lancez une analyse rapide.</p>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;text-align:left">
        <button onclick="lancerSuggestion('Quel est l\\'objectif principal du projet décrit dans nos documents ?')" style="background:#ffffff;border:1px solid #e2e8f0;padding:16px;border-radius:14px;cursor:pointer">
          <div style="font-weight:600;font-size:13.5px;color:#0f172a;margin-bottom:4px">Synthèse du projet</div>
          <div style="font-size:12px;color:#475569">Extraire la vision et les objectifs clés</div>
        </button>
        <button onclick="lancerSuggestion('Quelles sont les règles de sécurité et confidentialité des données ?')" style="background:#ffffff;border:1px solid #e2e8f0;padding:16px;border-radius:14px;cursor:pointer">
          <div style="font-weight:600;font-size:13.5px;color:#0f172a;margin-bottom:4px">Sécurité & Conformité</div>
          <div style="font-size:12px;color:#475569">Vérifier la protection des données</div>
        </button>
      </div>
    </div>`;
}

function lancerSuggestion(texte) {
  document.getElementById("msgs").innerHTML = "";
  document.getElementById("qin").value = texte;
  send();
}

function ciblerDoc(nom) {
  targetFile = (targetFile === nom) ? "all" : nom;
  const badge = document.getElementById("target-badge");
  if (targetFile === "all") badge.style.display = "none";
  else {
    document.getElementById("target-name").innerText = "Cible : " + targetFile.slice(0, 22);
    badge.style.display = "inline-flex";
  }
  chargerDonnees();
}

async function supprimerDoc(id, nom) {
  if (!confirm("Supprimer " + nom + " ?")) return;
  const r = await fetch("/api/v1/documents/" + id, { method: "DELETE", headers: { "Authorization": "Bearer " + tok } });
  if (r.ok) { if (targetFile === nom) ciblerDoc("all"); else chargerDonnees(); }
}

async function supprimerConv(e, id) {
  e.stopPropagation();
  const r = await fetch("/api/v1/conversations/" + id, { method: "DELETE", headers: { "Authorization": "Bearer " + tok } });
  if (r.ok) { if (currentConvId === id) resetChatUI(); chargerDonnees(); }
}

async function chargerDonnees() {
  const rd = await fetch("/api/v1/documents", { headers: { "Authorization": "Bearer " + tok } });
  if (rd.ok) {
    const docs = await rd.json();
    document.getElementById("doc-count").innerText = docs.length;
    document.getElementById("doc-list").innerHTML = docs.length ? docs.map(d => {
      const actif = targetFile === d.filename;
      return `<div class="drow" style="border-color:${actif ? '#dc2626' : '#e2e8f0'}">
        <div onclick="ciblerDoc('${d.filename}');fermerDrawers()" style="cursor:pointer;flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">
          <b>${d.filename}</b><br><span style="font-size:11px;color:#475569">${d.chunks_count} segments</span>
        </div>
        <span class="dpill" style="margin:0 8px">${d.department}</span>
        <button onclick="supprimerDoc(${d.id}, '${d.filename}')" class="del-conv">×</button>
      </div>`;
    }).join("") : '<p style="font-size:12px;color:#64748b">Aucun document indexé.</p>';
  }

  const rc = await fetch("/api/v1/conversations", { headers: { "Authorization": "Bearer " + tok } });
  if (rc.ok) {
    const convs = await rc.json();
    document.getElementById("conv-list").innerHTML = convs.map(c => `
      <div class="citem ${c.id === currentConvId ? 'active' : ''}" onclick="chargerConv(${c.id})">
        <span style="flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${c.title}</span>
        <button class="del-conv" onclick="supprimerConv(event, ${c.id})" title="Supprimer">×</button>
      </div>`).join("");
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
    <div style="padding:10px 0;border-bottom:1px solid #e2e8f0;font-size:12px">
      <b>${l.username}</b> <span style="color:#64748b">(${l.created_at})</span><br>
      <span class="dpill">${l.action}</span> <span style="color:#1e293b">${l.details}</span>
    </div>`).join("");
}

function add(role, txt, srcs) {
  if (!srcs) srcs = [];
  const c = document.getElementById("msgs");
  if (currentConvId === null && c.querySelector("h2")) c.innerHTML = "";
  const m = document.createElement("div");
  m.className = "msg " + role;
  let sh = "";
  if (srcs.length > 0) {
    const uniques = [...new Map(srcs.map(s => [s.filename, s])).values()];
    sh = '<div style="margin-top:12px;padding-top:10px;border-top:1px solid #e2e8f0">' +
      uniques.map(s => `<span style="display:inline-block;margin:4px 6px 0 0;background:#fef2f2;border:1px solid #fecaca;border-radius:7px;padding:4px 10px;font-size:12px;color:#991b1b"><b>${s.filename}</b> <span style="color:#dc2626">(${s.department})</span></span>`).join("") + '</div>';
  }
  const expBtn = role === "ai" ? `<div style="margin-top:10px"><button onclick="exporterWord(this)" style="background:#f8fafc;border:1px solid #e2e8f0;color:#475569;padding:4px 10px;border-radius:6px;font-size:11.5px;cursor:pointer">📥 Exporter en Word (.docx)</button></div>` : "";
  m.innerHTML = `<div class="av ${role}">${role === "ai" ? "AI" : "MOI"}</div><div class="mbody"><div class="mtxt">${txt}</div>${sh}${expBtn}</div>`;
  c.appendChild(m);
  c.scrollTop = c.scrollHeight;
}

async function send() {
  const i = document.getElementById("qin"), b = document.getElementById("sbtn"), q = i.value.trim();
  if (!q) return;
  add("user", q);
  i.value = ""; b.disabled = true; b.innerText = "...";

  const c = document.getElementById("msgs");
  const loader = document.createElement("div");
  loader.className = "msg ai";
  loader.innerHTML = '<div class="av ai">AI</div><div class="mbody" style="color:#475569">SUNIA réfléchit...</div>';
  c.appendChild(loader); c.scrollTop = c.scrollHeight;

  try {
    const r = await fetch("/api/v1/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json", "Authorization": "Bearer " + tok },
      body: JSON.stringify({ question: q, conversation_id: currentConvId, persona: document.getElementById("persona-sel").value, target_filename: targetFile, top_k: 2 })
    });
    if (!r.ok) throw new Error("HTTP " + r.status);
    const d = await r.json();
    loader.remove();
    currentConvId = d.conversation_id;
    add("ai", d.reponse, d.sources || []);
    chargerDonnees();
  } catch (e) {
    loader.remove();
    add("ai", "Erreur : " + e.message);
  }
  b.disabled = false; b.innerText = "Envoyer";
}

window.onload = function() {
  document.getElementById("btn-login").onclick = login;
  document.getElementById("login-pass").onkeypress = function(e) { if (e.key === "Enter") login(); };
  document.getElementById("btn-new").onclick = function() { resetChatUI(); chargerDonnees(); };
  document.getElementById("sbtn").onclick = send;
  document.getElementById("qin").onkeypress = function(e) { if (e.key === "Enter") send(); };
  document.getElementById("fin").onchange = async function() {
    const f = document.getElementById("fin"), st = document.getElementById("ustatus");
    if (!f.files.length) return;
    const fd = new FormData();
    fd.append("file", f.files[0]);
    fd.append("department", document.getElementById("dsel").value);
    st.style.color = "#475569"; st.innerText = "Indexation en cours...";
    const r = await fetch("/api/v1/documents/upload", { method: "POST", headers: { "Authorization": "Bearer " + tok }, body: fd });
    const d = await r.json();
    st.style.color = r.ok ? "#059669" : "#dc2626";
    st.innerText = r.ok ? "Indexé : " + d.segments_indexes + " segments." : "Erreur : " + d.detail;
    f.value = ""; chargerDonnees();
  };
};


async function logout() {
  if (tok) {
    await fetch("/api/v1/auth/logout", { method: "POST", headers: { "Authorization": "Bearer " + tok } });
  }
  location.reload();
}

async function exporterWord(btn) {
  const texte = btn.closest(".mbody").querySelector(".mtxt").innerText;
  const r = await fetch("/api/v1/export/docx", {
    method: "POST",
    headers: { "Content-Type": "application/json", "Authorization": "Bearer " + tok },
    body: JSON.stringify({ titre: "Compte rendu & Analyse SUNIA", contenu: texte })
  });
  if (r.ok) {
    const blob = await r.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = "SUNIA_Synthese.docx"; a.click();
  }
}

async function chargerUsers() {
  const r = await fetch("/api/v1/admin/users", { headers: { "Authorization": "Bearer " + tok } });
  if (!r.ok) return;
  const users = await r.json();
  document.getElementById("users-list").innerHTML = users.map(u => `
    <div class="drow">
      <div><b>${u.username}</b><br><span style="font-size:11px;color:#475569">${u.role} (${u.departments})</span></div>
      ${u.username !== 'admin.solutech' ? `<button onclick="supprimerUser('${u.username}')" class="del-conv">×</button>` : '<span class="dpill">Admin</span>'}
    </div>`).join("");
}

async function creerUtilisateur() {
  const username = document.getElementById("nu-name").value.trim();
  const password = document.getElementById("nu-pass").value;
  const role = document.getElementById("nu-role").value.trim();
  const departments = document.getElementById("nu-dept").value;
  if (!username || !password || !role) return alert("Remplissez tous les champs.");
  const r = await fetch("/api/v1/admin/users", {
    method: "POST",
    headers: { "Content-Type": "application/json", "Authorization": "Bearer " + tok },
    body: JSON.stringify({ username, password, role, departments })
  });
  if (r.ok) {
    document.getElementById("nu-name").value = "";
    document.getElementById("nu-pass").value = "";
    document.getElementById("nu-role").value = "";
    chargerUsers();
  }
}

async function supprimerUser(u) {
  if (!confirm("Supprimer le compte " + u + " ?")) return;
  const r = await fetch("/api/v1/admin/users/" + u, { method: "DELETE", headers: { "Authorization": "Bearer " + tok } });
  if (r.ok) chargerUsers();
}
