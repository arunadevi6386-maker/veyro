(() => {
    "use strict";
    VeyroAppearance.watch();

    const state = {
        templates: [], shortcuts: [], categories: [], actions: {},
        view: "home", category: "All", query: "", detail: null,
        runTarget: null, runToken: null, lastResult: "",
        builderId: null, builderActions: [], builderIcon: "sparkles",
    };
    const $ = (selector, root = document) => root.querySelector(selector);
    const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
    const iconMap = {
        sparkles:"fa-sparkles",wand:"fa-wand-magic-sparkles",message:"fa-message",brain:"fa-brain",scale:"fa-scale-balanced",lightbulb:"fa-lightbulb",
        checklist:"fa-list-check",calendar:"fa-calendar-days",clock:"fa-clock",target:"fa-bullseye",layers:"fa-layer-group",inbox:"fa-inbox",
        file:"fa-file-lines",pdf:"fa-file-pdf","search-file":"fa-file-circle-question",table:"fa-table",quote:"fa-quote-left",files:"fa-copy",
        microphone:"fa-microphone",waveform:"fa-wave-square",headphones:"fa-headphones",captions:"fa-closed-captioning",volume:"fa-volume-high",radio:"fa-radio",
        image:"fa-image",crop:"fa-crop-simple",palette:"fa-palette",scan:"fa-expand",gallery:"fa-images",camera:"fa-camera",
        pen:"fa-pen-nib",mail:"fa-envelope",reply:"fa-reply",megaphone:"fa-bullhorn",briefcase:"fa-briefcase",heart:"fa-heart",
        book:"fa-book-open",graduation:"fa-graduation-cap",quiz:"fa-circle-question",cards:"fa-clone",language:"fa-language",calculator:"fa-calculator",
        chart:"fa-chart-line",receipt:"fa-receipt",store:"fa-store",coins:"fa-coins",presentation:"fa-person-chalkboard",handshake:"fa-handshake",
        code:"fa-code",bug:"fa-bug",test:"fa-vial",terminal:"fa-terminal",database:"fa-database",git:"fa-code-branch",
        globe:"fa-globe",link:"fa-link",newspaper:"fa-newspaper",compare:"fa-code-compare",shield:"fa-shield-halved",compass:"fa-compass",
        sun:"fa-sun",moon:"fa-moon",coffee:"fa-mug-hot",journal:"fa-book",review:"fa-rotate",wellness:"fa-seedling",
        workflow:"fa-diagram-project",repeat:"fa-repeat",bell:"fa-bell",send:"fa-paper-plane",folder:"fa-folder",bolt:"fa-bolt",
    };
    const actionIcons = { accept_text:"fa-quote-left", compose_prompt:"fa-align-left", ask_ai:"fa-sparkles", transform_text:"fa-font", confirm:"fa-circle-check", open_feature:"fa-arrow-up-right-from-square", display_result:"fa-square-poll-horizontal" };
    const builderIcons = ["sparkles","wand","brain","checklist","calendar","file","microphone","image","pen","book","chart","code","globe","sun","workflow","bolt"];
    let toastTimer;
    let previousFocus = null;

    function escapeHtml(value) {
        const node = document.createElement("div");
        node.textContent = String(value ?? "");
        return node.innerHTML;
    }

    async function api(url, options = {}) {
        const response = await fetch(url, {
            ...options,
            headers: { "Content-Type": "application/json", ...(options.headers || {}) },
        });
        let payload = {};
        try { payload = await response.json(); } catch (_) { payload = {}; }
        if (!response.ok) {
            const error = new Error(payload.error || "Something went wrong. Please try again.");
            error.payload = payload;
            error.status = response.status;
            throw error;
        }
        return payload;
    }

    function toast(message) {
        const status = $("#pageStatus");
        status.textContent = message;
        status.classList.add("is-visible");
        clearTimeout(toastTimer);
        toastTimer = setTimeout(() => status.classList.remove("is-visible"), 2600);
    }

    function iconHtml(icon) {
        return `<i class="fa-solid ${iconMap[icon] || "fa-sparkles"}" aria-hidden="true"></i>`;
    }

    function setView(view) {
        state.view = view;
        $$("[data-view-panel]").forEach(panel => panel.classList.toggle("is-active", panel.dataset.viewPanel === view));
        $$(".shortcut-nav-item").forEach(button => button.classList.toggle("is-active", button.dataset.view === view));
        $(".shortcut-sidebar").classList.remove("is-open");
        $("#mobileNavToggle").setAttribute("aria-expanded", "false");
        if (view === "gallery") renderGallery();
        if (view === "mine") renderMine();
        if (view === "favorites") renderFavorites();
        window.scrollTo({ top: 0, behavior: "smooth" });
    }

    function cardFor(item, owned = false) {
        const card = $("#shortcutCardTemplate").content.firstElementChild.cloneNode(true);
        card.dataset.kind = owned ? "shortcut" : "template";
        card.dataset.id = String(item.id);
        $(".shortcut-icon", card).innerHTML = iconHtml(item.icon);
        $(".card-category", card).textContent = owned ? (item.source_template_id ? "Saved recipe" : "Personal shortcut") : item.category;
        $("h3", card).textContent = item.name;
        $(".card-description", card).textContent = item.description || "A custom Veyro workflow.";
        const pill = $(".availability-pill", card);
        pill.textContent = owned || item.availability === "available" ? "Ready to run" : "Setup required";
        pill.classList.toggle("requires-setup", !owned && item.availability !== "available");
        const favorite = $(".favorite-button", card);
        if (owned) {
            favorite.innerHTML = '<i class="fa-solid fa-pen" aria-hidden="true"></i>';
            favorite.setAttribute("aria-label", `Edit ${item.name}`);
            favorite.addEventListener("click", event => { event.stopPropagation(); openBuilder(item); });
        } else {
            favorite.classList.toggle("is-favorite", item.favorite);
            favorite.setAttribute("aria-label", `${item.favorite ? "Remove" : "Add"} ${item.name} ${item.favorite ? "from" : "to"} favorites`);
            favorite.addEventListener("click", event => { event.stopPropagation(); toggleFavorite(item); });
        }
        card.addEventListener("click", () => openDetail(item, owned));
        card.addEventListener("keydown", event => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); openDetail(item, owned); } });
        card.tabIndex = 0;
        return card;
    }

    function replaceGrid(selector, items, owned = false) {
        const grid = $(selector);
        grid.replaceChildren(...items.map(item => cardFor(item, owned)));
    }

    function renderHome() {
        const preferred = ["ai.summarize","productivity.daily-plan","writing.improve","learning.study-notes","developer.explain","routine.weekly"];
        replaceGrid("#recommendedGrid", preferred.map(id => state.templates.find(item => item.id === id)).filter(Boolean));
        const counts = new Map(state.categories.map(category => [category, state.templates.filter(item => item.category === category).length]));
        const grid = $("#categoryGrid");
        grid.replaceChildren(...state.categories.map(category => {
            const button = document.createElement("button");
            button.type = "button"; button.className = "category-tile";
            button.innerHTML = `${escapeHtml(category)}<span>${counts.get(category)} shortcuts</span>`;
            button.addEventListener("click", () => { state.category = category; setView("gallery"); renderFilters(); });
            return button;
        }));
    }

    function filteredTemplates(source = state.templates) {
        const query = state.query.trim().toLowerCase();
        return source.filter(item => {
            const matchesCategory = state.category === "All" || item.category === state.category;
            const haystack = [item.name,item.description,item.category,...item.keywords].join(" ").toLowerCase();
            return matchesCategory && (!query || haystack.includes(query));
        });
    }

    function renderFilters() {
        const filters = $("#categoryFilters");
        filters.replaceChildren(...["All", ...state.categories].map(category => {
            const button = document.createElement("button");
            button.type = "button"; button.className = "filter-chip";
            button.classList.toggle("is-active", state.category === category);
            button.textContent = category;
            button.addEventListener("click", () => { state.category = category; renderFilters(); renderGallery(); });
            return button;
        }));
    }

    function renderGallery() {
        const items = filteredTemplates();
        replaceGrid("#galleryGrid", items);
        $("#galleryCount").textContent = `${items.length} shortcut${items.length === 1 ? "" : "s"}`;
        $("#galleryGrid").hidden = items.length === 0;
        $("#galleryEmpty").hidden = items.length !== 0;
    }

    function renderMine() {
        const query = state.query.trim().toLowerCase();
        const items = state.shortcuts.filter(item => !query || [item.name,item.description].join(" ").toLowerCase().includes(query));
        replaceGrid("#myGrid", items, true);
        $("#myGrid").hidden = items.length === 0;
        $("#myEmpty").hidden = items.length !== 0;
    }

    function renderFavorites() {
        const items = filteredTemplates(state.templates.filter(item => item.favorite));
        replaceGrid("#favoritesGrid", items);
        $("#favoritesGrid").hidden = items.length === 0;
        $("#favoritesEmpty").hidden = items.length !== 0;
    }

    function showDialog(selector) {
        previousFocus = document.activeElement;
        const dialog = $(selector); dialog.hidden = false;
        document.body.style.overflow = "hidden";
        setTimeout(() => $("[tabindex='-1']", dialog)?.focus(), 0);
    }

    function hideDialog(selector) {
        $(selector).hidden = true;
        if ($$(".dialog-shell:not([hidden]),.builder-shell:not([hidden])").length === 0) document.body.style.overflow = "";
        previousFocus?.focus?.();
    }

    function openDetail(item, owned) {
        state.detail = { item, owned };
        const actionNames = owned ? item.actions.map(action => state.actions[action.type]?.label || action.type) : item.actions.map(action => state.actions[action.type]?.label || action.type);
        const content = $("#detailContent");
        content.innerHTML = `
            <div class="detail-icon">${iconHtml(item.icon)}</div>
            <p class="eyebrow">${escapeHtml(owned ? "My Shortcut" : item.category)}</p>
            <h2 id="detailTitle">${escapeHtml(item.name)}</h2>
            <p class="dialog-description">${escapeHtml(item.description)}</p>
            <div class="detail-meta"><span>${owned || item.availability === "available" ? "Ready to run" : "Setup required"}</span><span>${item.actions.length} action${item.actions.length === 1 ? "" : "s"}</span></div>
            ${item.availability_note ? `<p class="setup-note"><i class="fa-solid fa-circle-info"></i> ${escapeHtml(item.availability_note)}</p>` : ""}
            <div class="detail-actions-list">${actionNames.length ? actionNames.map((name,index) => `<div class="detail-action"><span>${index + 1}</span><p>${escapeHtml(name)}<small>${escapeHtml((owned ? item.actions[index] : item.actions[index]).type.replaceAll("_"," "))}</small></p></div>`).join("") : `<p class="setup-note">This recipe is visible for planning, but it has no executable actions until its integration is connected.</p>`}</div>
            <div class="detail-footer" id="detailFooter"></div>`;
        const footer = $("#detailFooter", content);
        if (owned) {
            footer.append(
                makeButton("Run shortcut", "primary-button", () => openRunner("shortcut", item)),
                makeButton("Edit", "secondary-button", () => { hideDialog("#detailDialog"); openBuilder(item); }),
                makeButton("Duplicate", "secondary-button", () => duplicateOwned(item)),
                makeButton("Delete", "secondary-button", () => deleteOwned(item)),
            );
        } else if (item.availability === "available") {
            footer.append(
                makeButton("Run shortcut", "primary-button", () => openRunner("template", item)),
                makeButton("Save to My Shortcuts", "secondary-button", () => saveTemplate(item)),
                makeButton(item.favorite ? "Remove favorite" : "Add favorite", "secondary-button", async () => { await toggleFavorite(item); hideDialog("#detailDialog"); }),
            );
        } else {
            const disabled = makeButton("Setup required", "secondary-button", () => {}); disabled.disabled = true; footer.append(disabled);
        }
        showDialog("#detailDialog");
    }

    function makeButton(text, className, handler) {
        const button = document.createElement("button");
        button.type = "button"; button.className = className; button.textContent = text; button.addEventListener("click", handler); return button;
    }

    async function toggleFavorite(item) {
        const desired = !item.favorite;
        try {
            await api(`/api/shortcuts/favorites/${encodeURIComponent(item.id)}`, { method:"PUT", body:JSON.stringify({ favorite:desired }) });
            item.favorite = desired;
            renderHome(); renderGallery(); renderFavorites();
            toast(desired ? "Added to favorites" : "Removed from favorites");
        } catch (error) { toast(error.message); }
    }

    async function saveTemplate(item) {
        try {
            const payload = await api(`/api/shortcuts/templates/${encodeURIComponent(item.id)}/save`, { method:"POST", body:"{}" });
            state.shortcuts.unshift(payload.shortcut); hideDialog("#detailDialog"); renderMine(); toast("Saved to My Shortcuts");
        } catch (error) { toast(error.message); }
    }

    async function duplicateOwned(item) {
        try {
            const payload = await api(`/api/shortcuts/${item.id}/duplicate`, { method:"POST", body:"{}" });
            state.shortcuts.unshift(payload.shortcut); hideDialog("#detailDialog"); renderMine(); toast("Shortcut duplicated");
        } catch (error) { toast(error.message); }
    }

    async function deleteOwned(item) {
        if (!window.confirm(`Delete “${item.name}”? This cannot be undone.`)) return;
        try {
            await api(`/api/shortcuts/${item.id}`, { method:"DELETE" });
            state.shortcuts = state.shortcuts.filter(shortcut => shortcut.id !== item.id);
            hideDialog("#detailDialog"); renderMine(); toast("Shortcut deleted");
        } catch (error) { toast(error.message); }
    }

    function openRunner(type, item) {
        hideDialog("#detailDialog");
        state.runTarget = { type, item };
        $("#runTitle").textContent = item.name;
        $("#runDescription").textContent = item.description;
        $("#runInput").value = ""; $("#runInputCount").textContent = "0 / 20,000";
        showRunPanel("setup"); showDialog("#runDialog"); setTimeout(() => $("#runInput").focus(), 0);
    }

    function showRunPanel(name) {
        $("#runSetup").hidden = name !== "setup";
        $("#runProgress").hidden = name !== "progress";
        $("#runResult").hidden = name !== "result";
        $("#runError").hidden = name !== "error";
    }

    function newRunToken() {
        const bytes = crypto.getRandomValues(new Uint8Array(16));
        return `run_${Array.from(bytes, b => b.toString(16).padStart(2,"0")).join("")}`;
    }

    async function executeRun(confirmed = false) {
        const input = $("#runInput").value.trim();
        if (!input) { toast("Add some input before running this shortcut"); $("#runInput").focus(); return; }
        state.runToken = newRunToken();
        showRunPanel("progress"); $("#runProgressText").textContent = "Running actions in order…";
        try {
            const payload = await api("/api/shortcuts/run", {
                method:"POST",
                body:JSON.stringify({ target_type:state.runTarget.type, target_id:state.runTarget.item.id, input, confirmed, run_token:state.runToken }),
            });
            const result = payload.result; state.lastResult = result.output;
            $("#resultTitle").textContent = result.title || "Result";
            $("#resultOutput").textContent = result.output;
            $("#resultSteps").replaceChildren(...result.steps.map(step => { const bar=document.createElement("span");bar.className="result-step";bar.title=`${step.position}. ${step.type.replaceAll("_"," ")}`;return bar; }));
            const link = $("#openResultLink"); link.hidden = !result.open_url; if (result.open_url) link.href = result.open_url;
            showRunPanel("result");
        } catch (error) {
            $("#runErrorText").textContent = error.message;
            $("#confirmRun").hidden = error.payload?.error_code !== "confirmation_required";
            showRunPanel("error");
        }
    }

    async function cancelCurrentRun() {
        if (!state.runToken) return;
        $("#runProgressText").textContent = "Cancellation requested…";
        try { await api(`/api/shortcuts/runs/${state.runToken}/cancel`, { method:"POST", body:"{}" }); }
        catch (_) { /* completion may win the race */ }
    }

    function openBuilder(item = null) {
        state.builderId = item?.id ?? null;
        state.builderIcon = item?.icon || "sparkles";
        state.builderActions = item ? JSON.parse(JSON.stringify(item.actions)) : [];
        $("#builderTitle").textContent = item ? "Edit Shortcut" : "New Shortcut";
        $("#builderName").value = item?.name || "";
        $("#builderDescription").value = item?.description || "";
        $("#builderError").textContent = "";
        renderIconPicker(); renderActionCatalog(); renderWorkflow();
        previousFocus = document.activeElement;
        $("#builderDialog").hidden = false; document.body.style.overflow = "hidden";
        setTimeout(() => $("#builderName").focus(), 0);
    }

    function closeBuilder() { hideDialog("#builderDialog"); }

    function renderIconPicker() {
        const picker = $("#iconPicker");
        picker.replaceChildren(...builderIcons.map(icon => {
            const button=document.createElement("button");button.type="button";button.className="icon-choice";button.classList.toggle("is-active",state.builderIcon===icon);button.setAttribute("aria-label",`Use ${icon} icon`);button.innerHTML=iconHtml(icon);button.addEventListener("click",()=>{state.builderIcon=icon;renderIconPicker();});return button;
        }));
    }

    function renderActionCatalog() {
        const catalog=$("#actionCatalog");
        catalog.replaceChildren(...Object.entries(state.actions).map(([type,meta])=>{
            const button=document.createElement("button");button.type="button";button.className="action-catalog-button";button.innerHTML=`<span><i class="fa-solid ${actionIcons[type] || "fa-circle"}"></i></span><strong>${escapeHtml(meta.label)}</strong>`;button.title=meta.description;button.addEventListener("click",()=>addAction(type));return button;
        }));
    }

    function defaultConfig(type) {
        return { compose_prompt:{instruction:"Use the following input:"}, ask_ai:{system:""}, transform_text:{operation:"trim"}, confirm:{message:"Continue with this action?"}, open_feature:{destination:"chat"}, display_result:{title:"Result"} }[type] || {};
    }

    function addAction(type) {
        if (state.builderActions.length >= 12) { $("#builderError").textContent="A shortcut can have up to 12 actions."; return; }
        state.builderActions.push({ id:`step_${Date.now().toString(36)}_${state.builderActions.length}`, type, config:defaultConfig(type), input:{source:"previous"} });
        renderWorkflow();
    }

    function renderWorkflow() {
        $("#builderActionCount").textContent=`${state.builderActions.length} of 12`;
        $("#workflowEmpty").hidden=state.builderActions.length>0;
        const list=$("#workflowList");
        list.replaceChildren(...state.builderActions.map((action,index)=>workflowActionNode(action,index)));
    }

    function workflowActionNode(action,index) {
        const meta=state.actions[action.type] || {label:action.type,description:""};
        const article=document.createElement("article");article.className="workflow-action";
        article.innerHTML=`<div class="workflow-action-head"><span class="step-number">${index+1}</span><div><strong>${escapeHtml(meta.label)}</strong><small>${escapeHtml(meta.description)}</small></div><div class="workflow-controls"><button type="button" data-move="up" aria-label="Move up"><i class="fa-solid fa-arrow-up"></i></button><button type="button" data-move="down" aria-label="Move down"><i class="fa-solid fa-arrow-down"></i></button><button type="button" data-remove aria-label="Remove action"><i class="fa-solid fa-trash"></i></button></div></div>`;
        $("[data-move='up']",article).disabled=index===0;$("[data-move='down']",article).disabled=index===state.builderActions.length-1;
        $("[data-move='up']",article).addEventListener("click",()=>moveAction(index,-1));$("[data-move='down']",article).addEventListener("click",()=>moveAction(index,1));$("[data-remove]",article).addEventListener("click",()=>{state.builderActions.splice(index,1);renderWorkflow();});
        if (meta.config_fields?.length) {
            const config=document.createElement("div");config.className="action-config";
            meta.config_fields.forEach(field=>{
                const label=document.createElement("label");label.textContent=field.label;
                let input;
                if(field.type==="select"){input=document.createElement("select");field.options.forEach(option=>{const node=document.createElement("option");node.value=option;node.textContent=option.replaceAll("_"," ");input.append(node);});}
                else if(field.type==="textarea"){input=document.createElement("textarea");input.rows=2;}else{input=document.createElement("input");input.type="text";}
                input.value=action.config[field.key] || "";input.required=field.required;input.addEventListener("input",()=>{action.config[field.key]=input.value;});label.append(input);config.append(label);
            });article.append(config);
        }
        if(index>0){const source=document.createElement("div");source.className="action-source";const label=document.createElement("label");label.textContent="Input source";const select=document.createElement("select");[{value:"previous",label:"Previous action"},{value:"input",label:"Original input"},...state.builderActions.slice(0,index).map(prior=>({value:`action:${prior.id}`,label:`Output: ${state.actions[prior.type]?.label || prior.type}`}))].forEach(option=>{const node=document.createElement("option");node.value=option.value;node.textContent=option.label;select.append(node);});select.value=action.input?.source || "previous";select.addEventListener("change",()=>{action.input={source:select.value};});label.append(select);source.append(label);article.append(source);}
        return article;
    }

    function moveAction(index,delta){const next=index+delta;if(next<0||next>=state.builderActions.length)return;[state.builderActions[index],state.builderActions[next]]=[state.builderActions[next],state.builderActions[index]];renderWorkflow();}

    async function saveBuilder() {
        const data={name:$("#builderName").value,description:$("#builderDescription").value,icon:state.builderIcon,actions:state.builderActions};
        $("#builderError").textContent="";
        try {
            const payload=await api(state.builderId?`/api/shortcuts/${state.builderId}`:"/api/shortcuts",{method:state.builderId?"PATCH":"POST",body:JSON.stringify(data)});
            if(state.builderId){const index=state.shortcuts.findIndex(item=>item.id===state.builderId);if(index>=0)state.shortcuts[index]=payload.shortcut;}else state.shortcuts.unshift(payload.shortcut);
            closeBuilder();renderMine();setView("mine");toast(state.builderId?"Shortcut updated":"Shortcut created");
        } catch(error){$("#builderError").textContent=error.message;}
    }

    function bindEvents() {
        $$(".shortcut-nav-item").forEach(button=>button.addEventListener("click",()=>setView(button.dataset.view)));
        $$('[data-go]').forEach(button=>button.addEventListener("click",()=>setView(button.dataset.go)));
        ["#sidebarCreate","#topCreate","#heroCreate","#mineCreate","#emptyCreate"].forEach(selector=>$(selector)?.addEventListener("click",()=>openBuilder()));
        $("#mobileNavToggle").addEventListener("click",()=>{const sidebar=$(".shortcut-sidebar");const open=sidebar.classList.toggle("is-open");$("#mobileNavToggle").setAttribute("aria-expanded",String(open));});
        $("#shortcutSearch").addEventListener("input",event=>{state.query=event.target.value; if(state.view==="home"&&state.query)setView("gallery");renderGallery();renderMine();renderFavorites();});
        $("#clearFilters").addEventListener("click",()=>{state.category="All";state.query="";$("#shortcutSearch").value="";renderFilters();renderGallery();});
        $$('[data-close="detail"]').forEach(node=>node.addEventListener("click",()=>hideDialog("#detailDialog")));$$('[data-close="run"]').forEach(node=>node.addEventListener("click",()=>hideDialog("#runDialog")));
        $("#runInput").addEventListener("input",event=>$("#runInputCount").textContent=`${event.target.value.length.toLocaleString()} / 20,000`);
        $("#runAction").addEventListener("click",()=>executeRun(false));$("#cancelRun").addEventListener("click",cancelCurrentRun);$("#runAgain").addEventListener("click",()=>showRunPanel("setup"));$("#runErrorBack").addEventListener("click",()=>showRunPanel("setup"));$("#confirmRun").addEventListener("click",()=>executeRun(true));
        $("#copyResult").addEventListener("click",async()=>{try{await navigator.clipboard.writeText(state.lastResult);toast("Result copied");}catch(_){toast("Copy is unavailable in this browser");}});
        $("#builderClose").addEventListener("click",closeBuilder);$("#builderSave").addEventListener("click",saveBuilder);
        document.addEventListener("keydown",event=>{if(event.key==="Escape"){if(!$("#builderDialog").hidden)closeBuilder();else if(!$("#runDialog").hidden)hideDialog("#runDialog");else if(!$("#detailDialog").hidden)hideDialog("#detailDialog");}});
    }

    async function init() {
        bindEvents(); renderFilters();
        try {
            const data=await api("/api/shortcuts/bootstrap");
            Object.assign(state,{templates:data.templates,shortcuts:data.shortcuts,categories:data.categories,actions:data.actions});
            renderHome();renderFilters();renderGallery();renderMine();renderFavorites();
            const launch = new URLSearchParams(window.location.search);
            const requestedView = launch.get("view");
            if (["home","gallery","mine","favorites"].includes(requestedView)) setView(requestedView);
            const runType = launch.get("run");
            const runId = launch.get("id");
            if (runType === "template") {
                const template = state.templates.find(item => item.id === runId && item.availability === "available");
                if (template) openRunner("template", template);
            } else if (runType === "shortcut") {
                const shortcut = state.shortcuts.find(item => String(item.id) === String(runId));
                if (shortcut) openRunner("shortcut", shortcut);
            }
        } catch(error) {
            $("#pageStatus").textContent=error.message;$("#pageStatus").classList.add("is-visible");
        }
    }
    init();
})();
