/* Decorative motion only: delegated Pointer Events also cover future controls. */
(() => {
    "use strict";
    const controls = 'button, a[href], [role="button"], [role="menuitem"], [role="tab"], [role="option"], summary';
    const icons = '.fa-solid, .fa-regular, .fa-brands, .fas, .far, .fab, .fa, .veyro-logo-mark, [data-icon-motion]';
    const busy = ':disabled, [aria-disabled="true"], [aria-busy="true"], .is-sending, .is-loading, .is-recording, .recording, .loading, .fa-spin, .fa-pulse, .fa-beat, .fa-bounce, .fa-shake, .fa-fade, .fa-flip, .fa-beat-fade, [data-icon-motion="off"]';
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const active = new Map();
    const hovered = new WeakSet();

    function primaryKind(control, icon) {
        const id = control.id || "";
        const classes = control.getAttribute("class") || "";
        const label = `${control.getAttribute("aria-label") || ""} ${control.getAttribute("title") || ""}`.toLowerCase();
        const names = icon.getAttribute("class") || "";
        const dataMotion = icon.getAttribute("data-icon-motion") || "";

        if (id === "settingsBtn") return "settings";
        if (id === "themeToggle") return "theme";
        if (id === "sendBtn") return "send";
        if (id === "searchBtn") return "search";
        if (id === "historyNav") return "history";
        if (id === "newChatBtn") return "new-chat";
        if (id === "sidebarToggle" || id === "mobileMenuBtn" || id === "hiddenTopbarMenuBtn") return "menu";
        if (id === "attachBtn") return "image";
        if (id === "micBtn") return "mic";
        if (id === "visionBtn") return "vision";
        if (id === "topbarRestoreBtn" || id === "topbarDisplayBtn") return "restore";
        if (classes.includes("recent-chat-actions") || dataMotion === "menu-dots") return "menu-dots";
        if (classes.includes("message-action-button") || classes.includes("copyBtn")) {
            if (/\bcopy\b/.test(label) || /copy/.test(names)) return "copy";
            if (/\b(edit|rename)\b/.test(label) || /(?:pen|pencil|edit)/.test(names)) return "edit";
            if (/\b(delete|trash|remove)\b/.test(label) || /trash|delete/.test(names)) return "delete";
        }
        if (id === "cancelEditResend" || id === "removeSelectedContext" || id === "cancelMediaComposerMode") return "close";
        if (classes.includes("workspace-panel-close")) return "close";
        if (/chevron|angle|arrow|caret/.test(names) && (
            control.closest(".topbar, .input-toolbar, .mobile-chat-actions") ||
            classes.includes("workspace-panel-close")
        )) return "arrow";
        return "";
    }

    function genericMotionFor(icon) {
        const names = icon.getAttribute('class') || '';
        if (/fa-(gear|gears|cog|cogs)\b/.test(names)) return ['rotate(24deg)', 'rotate(-4deg)'];
        if (/fa-(sun|moon|palette)\b/.test(names)) return ['rotate(16deg) scale(1.13)', 'rotate(-3deg) scale(1.02)'];
        if (/fa-paper-plane\b/.test(names)) return ['translate(5px, -5px)', 'translate(2px, -2px)'];
        if (/fa-(plus|xmark|times|close)\b/.test(names)) return ['rotate(16deg) scale(1.14)', 'rotate(-3deg) scale(1.02)'];
        if (/fa-(magnifying-glass|search)\b/.test(names)) return ['rotate(-5deg) scale(1.14)'];
        if (/fa-(bars|ellipsis|ellipsis-vertical)\b/.test(names)) return ['translateX(2.5px) scaleX(1.04)', 'translateX(-1.5px)'];
        if (/fa-(clock|history|clock-rotate-left)\b/.test(names)) return ['rotate(-24deg)', 'rotate(-10deg)'];
        if (/fa-(copy|clone)\b/.test(names)) return ['translate(1.5px, -1.5px)', 'translate(-1px, 1px)'];
        if (/fa-(pen|pencil|edit)\b/.test(names)) return ['translate(2px, -2px)'];
        if (/fa-trash/.test(names)) return ['rotate(-7deg)', 'rotate(5deg)'];
        if (/fa-microphone/.test(names)) return ['scale(1.1)'];
        if (/fa-(image|camera)\b/.test(names)) return ['scale(1.09)'];
        if (/fa-(chevron|angle|arrow|caret)-left\b/.test(names)) return ['translateX(-2px)'];
        if (/fa-(chevron|angle|arrow|caret)-right\b/.test(names)) return ['translateX(2px)'];
        if (/fa-(chevron|angle|arrow|caret)-up\b/.test(names)) return ['translateY(-2px)'];
        if (/fa-(chevron|angle|arrow|caret)-down\b/.test(names)) return ['translateY(2px)'];
        return ['scale(1.08)'];
    }

    function motionFor(icon, control) {
        const kind = primaryKind(control, icon);
        const names = icon.getAttribute("class") || "";
        if (kind === "settings") return ['rotate(78deg)', 'rotate(94deg)', 'rotate(88deg)'];
        if (kind === "theme") return ['scale(.88) rotate(0deg)', 'scale(1.08) rotate(158deg)', 'scale(1.03) rotate(174deg)', 'scale(1) rotate(180deg)'];
        if (kind === "send") return ['scale(.88, .94)', 'translate(6px, -6px) scale(1.04, .96)', 'translate(2px, -2px)'];
        if (kind === "search") return ['rotate(-7deg) scale(1.16)', 'rotate(2deg) scale(1.03)', 'rotate(0deg) scale(1)'];
        if (kind === "history") return ['translateX(-4px) rotate(-62deg)', 'translateX(-2px) rotate(-46deg)', 'translateX(0) rotate(-52deg)', 'translateX(0) rotate(0deg)'];
        if (kind === "new-chat") return ['rotate(88deg) scale(1.13)', 'rotate(96deg) scale(.98)', 'rotate(90deg) scale(1)'];
        if (kind === "close") return ['rotate(-18deg) scale(.84)', 'rotate(7deg) scale(1.03)', 'rotate(0deg) scale(1)'];
        if (kind === "menu") return ['translateX(3px) scaleX(.82)', 'translateX(-2px) scaleX(1.06)', 'translateX(0) scaleX(1)'];
        if (kind === "copy") return ['translate(4px, -3px)', 'translate(-2px, 2px)', 'translate(2px, -1px)', 'translate(0)'];
        if (kind === "edit") return ['translate(4px, 4px) rotate(8deg)', 'translate(-3px, -3px) rotate(-7deg)', 'translate(2px, -2px) rotate(3deg)', 'translate(0) rotate(0deg)'];
        if (kind === "delete") return ['translateX(-3px)', 'translateX(5px)', 'translateX(-4px)', 'translateX(2px)', 'translateX(0)'];
        if (kind === "image") return ['rotate(-7deg) scale(1.14)', 'rotate(4deg) scale(1.02)', 'rotate(0deg) scale(1)'];
        if (kind === "mic") return ['translateY(-4px) scale(1.08)', 'translateY(3px) scale(.98)', 'translateY(0) scale(1)'];
        if (kind === "vision") return ['scaleX(.88) scaleY(1.08)', 'scaleX(1.08) scaleY(.94)', 'scale(1)'];
        if (kind === "arrow") {
            if (/left/.test(names)) return ['translateX(-5px)', 'translateX(-1px)', 'translateX(0)'];
            if (/right/.test(names)) return ['translateX(5px)', 'translateX(1px)', 'translateX(0)'];
            if (/up/.test(names)) return ['translateY(-5px)', 'translateY(-1px)', 'translateY(0)'];
            return ['translateY(5px)', 'translateY(1px)', 'translateY(0)'];
        }
        if (kind === "menu-dots") return ['translateX(3px) scaleX(1.16)', 'translateX(-3px) scaleX(.92)', 'translateX(2px) scaleX(1.05)', 'translateX(0) scaleX(1)'];
        return genericMotionFor(icon);
    }

    function durationFor(icon, control) {
        const kind = primaryKind(control, icon);
        if (kind === "settings") return 500;
        if (kind === "theme" || kind === "history") return 510;
        if (kind === "delete") return 500;
        if (kind === "send" || kind === "edit") return 490;
        if (kind === "copy") return 480;
        if (kind === "search" || kind === "new-chat") return 470;
        if (kind === "image" || kind === "mic" || kind === "vision" || kind === "menu-dots") return 460;
        if (kind === "menu" || kind === "close") return 450;
        if (kind === "arrow" || kind === "restore") return 420;
        return 450;
    }

    function isFunctional(icon, control, ownAnimation) {
        if (!icon.isConnected || icon.closest(busy) || control.matches(busy)) return true;
        // CSS and application WAAPI animations always take priority, including
        // animations on ::before glyphs and states that start after pointerdown.
        return [icon, control].some(node =>
            node.getAnimations({ subtree: node === icon }).some(animation =>
                animation !== ownAnimation && !(animation instanceof CSSTransition)
                && animation.playState !== 'finished' && animation.playState !== 'idle'
            )
        );
    }

    function stop(icon) {
        const entry = active.get(icon);
        if (!entry) return;
        active.delete(icon);
        entry.animation.cancel();
        if (!active.size) observer.disconnect();
    }

    const observer = new MutationObserver(() => {
        for (const [icon, entry] of active) {
            if (isFunctional(icon, entry.control, entry.animation)) stop(icon);
        }
    });

    function animateControl(control) {
        if (reducedMotion.matches || !Element.prototype.animate) return;
        control.querySelectorAll(icons).forEach(icon => {
            // Nested controls own their icons. Text, initials and status dots
            // never participate; a decorative standalone logo stays still.
            if (icon.closest(controls) !== control) return;
            const previous = active.get(icon);
            if (isFunctional(icon, control, previous?.animation)) return;
            stop(icon);
            const base = getComputedStyle(icon).transform;
            const rest = base === 'none' ? '' : base;
            const frames = ['', ...motionFor(icon, control), ''].map(transform => ({
                transform: `${rest} ${transform}`.trim() || 'none'
            }));
            const animation = icon.animate(frames, {
                duration: durationFor(icon, control), iterations: 1,
                easing: 'cubic-bezier(0.2, 0.72, 0.25, 1)', fill: 'none'
            });
            active.set(icon, { animation, control });
            animation.onfinish = () => stop(icon);
            // Observe only during a micro-interaction; no permanent DOM scan.
            observer.observe(document.body, {
                subtree: true, childList: true, attributes: true,
                attributeFilter: ['class', 'style', 'disabled', 'aria-disabled', 'aria-busy']
            });
        });
    }

    document.addEventListener('pointerover', event => {
        if (event.pointerType !== 'mouse') return;
        const control = event.target.closest?.(controls);
        if (!control || hovered.has(control)) return;
        hovered.add(control);
        if (event.relatedTarget instanceof Node && control.contains(event.relatedTarget)) return;
        animateControl(control);
    }, { passive: true });

    document.addEventListener('pointerout', event => {
        if (event.pointerType !== 'mouse') return;
        // Rearm every exited ancestor, including rows with nested action
        // buttons. Replacing a hovered glyph does not constitute a new entry.
        let control = event.target.closest?.(controls);
        while (control) {
            if (event.relatedTarget instanceof Node && control.contains(event.relatedTarget)) break;
            hovered.delete(control);
            control = control.parentElement?.closest(controls);
        }
    }, { passive: true });

    document.addEventListener('pointerdown', event => {
        if (event.pointerType !== 'touch' && event.pointerType !== 'pen') return;
        if (!event.isPrimary) return;
        const control = event.target.closest?.(controls);
        if (control) animateControl(control);
    }, { passive: true });

    reducedMotion.addEventListener('change', () => {
        if (reducedMotion.matches) for (const icon of active.keys()) stop(icon);
    });
})();
