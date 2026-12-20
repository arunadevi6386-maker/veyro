/* Veyro Voice 2.0: theme-reactive liquid renderer. Purely presentational. */
(function (global) {
    "use strict";

    const STATES = Object.freeze(["idle", "listening", "thinking", "speaking", "error"]);
    const STATE_INDEX = Object.freeze({ idle: 0, listening: 1, thinking: 2, speaking: 3, error: 4 });
    const STATE_ACCENTS = Object.freeze({
        idle: [0.49, 0.67, 1.0],
        listening: [0.20, 0.80, 1.0],
        thinking: [0.78, 0.43, 1.0],
        speaking: [0.28, 0.98, 0.84],
        error: [1.0, 0.25, 0.42],
    });
    const TAU = Math.PI * 2;
    const clamp = (value, minimum = 0, maximum = 1) => Math.max(minimum, Math.min(maximum, Number(value) || 0));
    const VERTEX_SHADER = `
        attribute vec2 aPosition;
        varying vec2 vUv;
        void main() {
            vUv = (aPosition + 1.0) * 0.5;
            gl_Position = vec4(aPosition, 0.0, 1.0);
        }
    `;
    const FRAGMENT_SHADER = `
        precision mediump float;
        varying vec2 vUv;
        uniform float uTime;
        uniform float uLevel;
        uniform float uMode;
        uniform float uMotion;
        uniform float uLightTheme;
        uniform float uMonochrome;
        uniform vec3 uStateAccent;
        uniform vec3 uUserAccent;
        uniform sampler2D uTexture;

        float hash(vec2 point) {
            return fract(sin(dot(point, vec2(127.1, 311.7))) * 43758.5453);
        }
        float noise(vec2 point) {
            vec2 cell = floor(point);
            vec2 part = fract(point);
            part = part * part * (3.0 - 2.0 * part);
            return mix(
                mix(hash(cell), hash(cell + vec2(1.0, 0.0)), part.x),
                mix(hash(cell + vec2(0.0, 1.0)), hash(cell + vec2(1.0, 1.0)), part.x),
                part.y
            );
        }
        float fbm(vec2 point) {
            float value = 0.0;
            float amplitude = 0.5;
            for (int index = 0; index < 4; index++) {
                value += amplitude * noise(point);
                point = point * 2.04 + vec2(1.31, -0.57);
                amplitude *= 0.5;
            }
            return value;
        }
        mat2 rotate2d(float angle) {
            float sine = sin(angle);
            float cosine = cos(angle);
            return mat2(cosine, -sine, sine, cosine);
        }
        float stateWeight(float state) {
            return 1.0 - smoothstep(0.0, 0.82, abs(uMode - state));
        }
        float bell(float value, float width) {
            return exp(-(value * value) / width);
        }

        void main() {
            vec2 position = (vUv - 0.5) * 2.0;
            float distanceFromCenter = length(position) / 0.69;
            float angle = atan(position.y, position.x);
            float listening = stateWeight(1.0);
            float thinking = stateWeight(2.0);
            float speaking = stateWeight(3.0);
            float errorState = stateWeight(4.0);
            float energy = clamp(uLevel, 0.0, 1.0);
            float time = uTime * uMotion;
            float breathing = 0.5 + 0.5 * sin(time * (0.72 + listening * 0.32));
            float actualPush = energy * (listening * 0.78 + speaking * 1.12);
            vec3 selectedAccent = mix(uStateAccent, uUserAccent, 0.38 * (1.0 - errorState * 0.76));
            float outerGlow = exp(-pow((distanceFromCenter - 1.01) * 6.3, 2.0)) * (0.15 + 0.07 * breathing);
            float sphereMask = 1.0 - smoothstep(0.985, 1.025, distanceFromCenter);
            vec3 color = mix(vec3(0.09, 0.16, 0.54), selectedAccent, 0.24);

            if (distanceFromCenter < 1.07) {
                vec2 sphere = position / 0.69;
                float centerMask = 1.0 - smoothstep(0.62, 0.99, distanceFromCenter);
                float stateSpeed = 0.16 + listening * 0.17 + thinking * 0.27 + speaking * 0.25 + errorState * 0.08;
                float twist = (0.16 * sin(time * stateSpeed) + 0.12 * cos(sphere.y * 3.7 + time * 0.23))
                    * centerMask * (0.55 + thinking * 0.48 + actualPush * 0.38);
                vec2 flow = rotate2d(twist) * sphere;
                float firstNoise = fbm(flow * 2.15 + vec2(time * stateSpeed, -time * stateSpeed * 0.72));
                float secondNoise = fbm(flow * 3.35 + vec2(-time * stateSpeed * 0.71, time * stateSpeed * 0.63) + firstNoise * 0.44);
                vec2 current = vec2(
                    sin(flow.y * 5.1 + time * 0.45 + firstNoise * 4.0),
                    cos(flow.x * 4.4 - time * 0.39 + secondNoise * 3.7)
                );
                float displacement = (0.026 + thinking * 0.036 + actualPush * 0.054) * centerMask;
                vec2 advected = flow + current * displacement
                    + vec2(firstNoise - 0.5, secondNoise - 0.5) * 0.052 * centerMask;
                vec3 movingTexture = texture2D(uTexture, 0.5 + advected * 0.455).rgb;
                vec3 stableTexture = texture2D(uTexture, 0.5 + sphere * 0.455).rgb;
                vec3 liquid = mix(movingTexture, stableTexture, smoothstep(0.69, 0.98, distanceFromCenter));
                float interior = 1.0 - smoothstep(0.67, 0.95, distanceFromCenter);

                float ribbonShape = sphere.y + 0.22 * sin(sphere.x * 3.65 + time * 0.31) + 0.28 * (firstNoise - 0.5);
                float ribbon = pow(0.5 + 0.5 * sin((ribbonShape + sphere.x * 0.16) * 12.8 - time * 0.72 + secondNoise * 2.1), 18.0);
                float violetRibbon = pow(0.5 + 0.5 * sin((sphere.y - sphere.x * 0.43) * 16.1 + time * 0.84 + firstNoise * 4.0), 28.0);
                vec3 ribbonAccent = mix(vec3(0.18, 0.84, 1.0), selectedAccent, 0.52);
                liquid += ribbonAccent * ribbon * interior * (0.19 + actualPush * 0.31 + thinking * 0.08);
                liquid += mix(vec3(0.72, 0.28, 1.0), uUserAccent, 0.24) * violetRibbon * interior * 0.11;

                vec2 beamCenter = vec2(-0.34 + 0.16 * sin(time * 0.24), 0.36 + 0.13 * cos(time * 0.29));
                float beam = exp(-dot(sphere - beamCenter, sphere - beamCenter) * 4.8);
                liquid += mix(vec3(0.08, 0.17, 0.31), uUserAccent * 0.28, 0.22) * beam;

                float pressurePhase = fract(time * 0.31);
                float pressureWave = bell(distanceFromCenter - (0.13 + pressurePhase * 0.78), 0.0009)
                    * listening * energy;
                liquid += mix(vec3(0.08, 0.65, 0.95), uUserAccent, 0.28) * pressureWave * 0.42 * interior;

                float speakingPulse = speaking * energy * (0.58 + 0.42 * sin(time * 8.7));
                liquid += selectedAccent * speakingPulse * 0.13 * interior;

                for (int node = 0; node < 2; node++) {
                    float nodeIndex = float(node);
                    float nodeAngle = time * (node == 0 ? 0.48 : -0.36) + nodeIndex * 3.14;
                    vec2 nodePosition = vec2(cos(nodeAngle), sin(nodeAngle * 1.13)) * (0.34 + nodeIndex * 0.13);
                    float spark = exp(-dot(sphere - nodePosition, sphere - nodePosition) * 105.0);
                    liquid += mix(vec3(0.28, 0.57, 1.0), mix(vec3(1.0, 0.34, 0.84), uUserAccent, 0.32), nodeIndex)
                        * spark * 0.27 * thinking;
                }

                float errorFissure = pow(0.5 + 0.5 * sin((sphere.x + sphere.y * 0.74) * 19.0 + secondNoise * 5.0 - time * 0.55), 34.0);
                liquid += vec3(1.0, 0.18, 0.31) * errorFissure * errorState * interior * (0.12 + 0.06 * breathing);

                float lens = bell(sphere.x + 0.49, 0.125) * bell(sphere.y - 0.59, 0.052);
                liquid += vec3(0.35, 0.43, 0.68) * lens * 0.29;
                float edge = bell(distanceFromCenter - 0.968, 0.0029);
                float cyanSide = 0.5 + 0.5 * cos(angle - 0.12);
                vec3 rim = mix(vec3(0.88, 0.27, 1.0), vec3(0.13, 0.91, 1.0), cyanSide);
                liquid += mix(rim, uUserAccent, 0.18) * edge * 0.62;
                liquid *= 0.87 + 0.13 * smoothstep(0.13, 0.9, distanceFromCenter);
                liquid += selectedAccent * uLightTheme * 0.035 * interior;
                liquid = mix(liquid, liquid * vec3(1.18, 0.73, 0.78), errorState * 0.28);
                color = mix(color, liquid, sphereMask);
            }

            float alpha = clamp(sphereMask + outerGlow * (1.0 - sphereMask), 0.0, 1.0);
            color += selectedAccent * outerGlow * (0.16 + uLightTheme * 0.07);
            float luminance = dot(color, vec3(0.2126, 0.7152, 0.0722));
            color = mix(color, vec3(luminance), uMonochrome);
            gl_FragColor = vec4(clamp(color, 0.0, 1.0), alpha);
        }
    `;

    function create(host, options = {}) {
        if (!host?.appendChild) throw new Error("Veyro Voice Orb requires a host element.");
        if (host.querySelector(".vy-voice-orb-renderer")) throw new Error("Veyro Voice Orb is already mounted.");

        const renderer = document.createElement("div");
        renderer.className = "vy-voice-orb-renderer";
        renderer.setAttribute("aria-hidden", "true");
        renderer.innerHTML = '<div class="vy-voice-orb-backlight"></div><canvas></canvas>';
        host.appendChild(renderer);

        let canvas = renderer.querySelector("canvas");
        const backlight = renderer.querySelector(".vy-voice-orb-backlight");
        const textureImage = new Image();
        const reducedMotion = global.matchMedia?.("(prefers-reduced-motion: reduce)");
        const systemTheme = global.matchMedia?.("(prefers-color-scheme: light)");
        let state = STATES.includes(options.state) ? options.state : "idle";
        let currentMode = STATE_INDEX[state];
        let wantedMode = currentMode;
        let inputLevel = 0;
        let outputLevel = 0;
        let renderedLevel = 0;
        let accent = [0.31, 0.55, 1.0];
        let lightTheme = 0;
        let monochrome = 0;
        let active = options.active !== false;
        let documentVisible = !document.hidden;
        let intersecting = true;
        let destroyed = false;
        let animationFrame = 0;
        let previousFrame = 0;
        let lastRenderedAt = 0;
        let elapsed = 0;
        let gl = null;
        let program = null;
        let texture = null;
        let vertexBuffer = null;
        let uniforms = null;
        let fallbackContext = null;
        let resizeObserver = null;
        let intersectionObserver = null;
        let appearanceObserver = null;
        let contextLostHandler = null;

        textureImage.decoding = "async";
        textureImage.src = options.textureUrl || "/static/voice/orb/idle.png?v=orb-liquid-v1";

        function compileShader(type, source) {
            const shader = gl.createShader(type);
            gl.shaderSource(shader, source);
            gl.compileShader(shader);
            if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
                const message = gl.getShaderInfoLog(shader);
                gl.deleteShader(shader);
                throw new Error(message || "Voice Orb shader compilation failed.");
            }
            return shader;
        }

        function uploadTexture() {
            if (!gl || !texture || destroyed || !textureImage.naturalWidth) return;
            gl.activeTexture(gl.TEXTURE0);
            gl.bindTexture(gl.TEXTURE_2D, texture);
            gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
            gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, textureImage);
        }

        function setupWebGL() {
            try {
                gl = canvas.getContext("webgl", {
                    alpha: true,
                    antialias: false,
                    depth: false,
                    stencil: false,
                    premultipliedAlpha: false,
                    preserveDrawingBuffer: false,
                    powerPreference: "low-power",
                });
                if (!gl) return false;
                const vertexShader = compileShader(gl.VERTEX_SHADER, VERTEX_SHADER);
                const fragmentShader = compileShader(gl.FRAGMENT_SHADER, FRAGMENT_SHADER);
                program = gl.createProgram();
                gl.attachShader(program, vertexShader);
                gl.attachShader(program, fragmentShader);
                gl.linkProgram(program);
                gl.deleteShader(vertexShader);
                gl.deleteShader(fragmentShader);
                if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program));
                gl.useProgram(program);
                vertexBuffer = gl.createBuffer();
                gl.bindBuffer(gl.ARRAY_BUFFER, vertexBuffer);
                gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1]), gl.STATIC_DRAW);
                const position = gl.getAttribLocation(program, "aPosition");
                gl.enableVertexAttribArray(position);
                gl.vertexAttribPointer(position, 2, gl.FLOAT, false, 0, 0);
                uniforms = {
                    time: gl.getUniformLocation(program, "uTime"),
                    level: gl.getUniformLocation(program, "uLevel"),
                    mode: gl.getUniformLocation(program, "uMode"),
                    motion: gl.getUniformLocation(program, "uMotion"),
                    light: gl.getUniformLocation(program, "uLightTheme"),
                    monochrome: gl.getUniformLocation(program, "uMonochrome"),
                    stateAccent: gl.getUniformLocation(program, "uStateAccent"),
                    userAccent: gl.getUniformLocation(program, "uUserAccent"),
                    texture: gl.getUniformLocation(program, "uTexture"),
                };
                texture = gl.createTexture();
                gl.bindTexture(gl.TEXTURE_2D, texture);
                gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
                gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
                gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
                gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
                gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([10, 19, 66, 255]));
                gl.uniform1i(uniforms.texture, 0);
                textureImage.addEventListener("load", uploadTexture, { once: true });
                if (textureImage.complete && textureImage.naturalWidth) uploadTexture();
                renderer.dataset.renderer = "webgl";
                return true;
            } catch (error) {
                console.warn("Veyro Voice Orb: WebGL unavailable; using Canvas fallback.", error?.message || error);
                gl = null;
                return false;
            }
        }

        function enableCanvasFallback() {
            const replacement = document.createElement("canvas");
            canvas.replaceWith(replacement);
            canvas = replacement;
            fallbackContext = canvas.getContext("2d", { alpha: true });
            renderer.dataset.renderer = fallbackContext ? "canvas" : "css";
            renderer.classList.toggle("is-css-fallback", !fallbackContext);
        }

        function parseColor(value) {
            if (typeof value !== "string" || !value.trim()) return null;
            const sample = document.createElement("span");
            sample.style.color = "";
            sample.style.color = value.trim();
            if (!sample.style.color) return null;
            sample.style.position = "absolute";
            sample.style.visibility = "hidden";
            renderer.appendChild(sample);
            const normalized = global.getComputedStyle(sample).color;
            sample.remove();
            const rgb = normalized.match(/^rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)/i);
            if (rgb) return rgb.slice(1, 4).map((channel) => clamp(Number(channel) / 255));
            try {
                const colorCanvas = document.createElement("canvas");
                colorCanvas.width = colorCanvas.height = 1;
                const context = colorCanvas.getContext("2d");
                context.fillStyle = "#000";
                context.fillStyle = normalized;
                context.fillRect(0, 0, 1, 1);
                const pixel = context.getImageData(0, 0, 1, 1).data;
                return [pixel[0] / 255, pixel[1] / 255, pixel[2] / 255];
            } catch (_error) {
                return null;
            }
        }

        function syncAppearance() {
            if (destroyed) return;
            const root = document.documentElement;
            const computed = global.getComputedStyle(root);
            const rawAccent = computed.getPropertyValue("--accent-color").trim();
            const parsedAccent = parseColor(rawAccent);
            accent = parsedAccent || [0.31, 0.55, 1.0];
            const preference = root.dataset.themePreference || root.dataset.theme || "dark";
            const resolvedTheme = preference === "system"
                ? (systemTheme?.matches ? "light" : "dark")
                : (root.dataset.theme || preference);
            lightTheme = resolvedTheme === "light" ? 1 : 0;
            monochrome = resolvedTheme === "monochrome" ? 1 : 0;
            renderer.dataset.theme = resolvedTheme;
            renderer.style.setProperty("--vy-orb-accent", parsedAccent ? rawAccent : "#4f8cff");
            if (reducedMotion?.matches) requestDraw();
        }

        function targetFrameInterval() {
            if (reducedMotion?.matches) return Infinity;
            const mobile = global.matchMedia?.("(max-width: 480px)")?.matches === true;
            if (mobile) return 1000 / 30;
            if (state === "listening" || state === "speaking") return 1000 / 45;
            if (state === "thinking") return 1000 / 30;
            return 1000 / 20;
        }

        function resize() {
            const size = Math.max(1, Math.round(renderer.clientWidth || host.clientWidth || 260));
            const mobileCap = global.matchMedia?.("(max-width: 480px)")?.matches ? 1.5 : 2;
            const density = Math.min(global.devicePixelRatio || 1, mobileCap);
            const pixels = Math.max(1, Math.round(size * density));
            if (canvas.width === pixels && canvas.height === pixels) return;
            canvas.width = pixels;
            canvas.height = pixels;
            if (gl) gl.viewport(0, 0, pixels, pixels);
        }

        function rgb(channels, alpha = 1) {
            return `rgba(${channels.map((channel) => Math.round(channel * 255)).join(",")},${alpha})`;
        }

        function drawCanvasFallback() {
            if (!fallbackContext) return;
            const context = fallbackContext;
            const width = canvas.width;
            const middle = width / 2;
            const radius = width * 0.335;
            const stateAccent = STATE_ACCENTS[state];
            const mixedAccent = stateAccent.map((channel, index) => channel * 0.62 + accent[index] * 0.38);
            context.clearRect(0, 0, width, width);
            context.save();
            context.translate(middle, middle);
            context.beginPath();
            context.arc(0, 0, radius, 0, TAU);
            context.clip();
            const drift = Math.sin(elapsed * 0.31) * 0.035 + Math.cos(elapsed * 0.19) * 0.018;
            context.rotate(drift);
            const scale = 1.07 + renderedLevel * 0.035;
            if (textureImage.complete && textureImage.naturalWidth) {
                context.save();
                context.scale(scale, scale);
                context.drawImage(textureImage, -radius, -radius, radius * 2, radius * 2);
                context.restore();
            } else {
                const gradient = context.createRadialGradient(-radius * 0.36, -radius * 0.36, 1, 0, 0, radius);
                gradient.addColorStop(0, "#cb7cfb");
                gradient.addColorStop(0.44, "#0645c7");
                gradient.addColorStop(1, "#15106a");
                context.fillStyle = gradient;
                context.fillRect(-radius, -radius, radius * 2, radius * 2);
            }
            for (let index = 0; index < 5; index += 1) {
                const phase = elapsed * (0.34 + index * 0.035) + index * 0.91;
                const y = Math.sin(phase) * radius * 0.55;
                context.beginPath();
                context.moveTo(-radius, y);
                context.bezierCurveTo(-radius * 0.25, y - radius * 0.32 * Math.sin(phase), radius * 0.2, y + radius * 0.28 * Math.cos(phase), radius, y * 0.6);
                context.lineWidth = radius * (0.012 + renderedLevel * 0.01);
                context.strokeStyle = rgb(index % 2 ? mixedAccent : [0.30, 0.82, 1.0], 0.12 + renderedLevel * 0.20);
                context.stroke();
            }
            context.restore();
            context.beginPath();
            context.arc(middle, middle, radius, 0, TAU);
            context.lineWidth = width * 0.006;
            context.strokeStyle = rgb(mixedAccent, 0.72);
            context.stroke();
        }

        function draw(now) {
            animationFrame = 0;
            if (destroyed || !active || !documentVisible || !intersecting) return;
            const frameInterval = targetFrameInterval();
            if (lastRenderedAt && now - lastRenderedAt < frameInterval) {
                animationFrame = global.requestAnimationFrame(draw);
                return;
            }
            resize();
            const delta = Math.min(0.06, Math.max(0, (now - previousFrame) / 1000 || 0.016));
            previousFrame = now;
            lastRenderedAt = now;
            if (!reducedMotion?.matches) elapsed += delta;
            const targetLevel = state === "listening" ? inputLevel : state === "speaking" ? outputLevel : 0;
            renderedLevel += (targetLevel - renderedLevel) * Math.min(1, delta * (targetLevel > renderedLevel ? 13 : 7));
            currentMode += (wantedMode - currentMode) * Math.min(1, delta * 5.2);
            const stateAccent = STATE_ACCENTS[state];

            if (gl) {
                gl.useProgram(program);
                gl.activeTexture(gl.TEXTURE0);
                gl.bindTexture(gl.TEXTURE_2D, texture);
                gl.uniform1f(uniforms.time, elapsed);
                gl.uniform1f(uniforms.level, renderedLevel);
                gl.uniform1f(uniforms.mode, currentMode);
                gl.uniform1f(uniforms.motion, reducedMotion?.matches ? 0 : 1);
                gl.uniform1f(uniforms.light, lightTheme);
                gl.uniform1f(uniforms.monochrome, monochrome);
                gl.uniform3f(uniforms.stateAccent, ...stateAccent);
                gl.uniform3f(uniforms.userAccent, ...accent);
                gl.clearColor(0, 0, 0, 0);
                gl.clear(gl.COLOR_BUFFER_BIT);
                gl.drawArrays(gl.TRIANGLES, 0, 6);
            } else {
                drawCanvasFallback();
            }
            if (!reducedMotion?.matches) animationFrame = global.requestAnimationFrame(draw);
        }

        function requestDraw() {
            if (!animationFrame && !destroyed && active && documentVisible && intersecting) {
                previousFrame = 0;
                lastRenderedAt = 0;
                animationFrame = global.requestAnimationFrame(draw);
            }
        }

        function stopDrawing() {
            if (!animationFrame) return;
            global.cancelAnimationFrame(animationFrame);
            animationFrame = 0;
        }

        function setState(nextState) {
            if (!STATES.includes(nextState)) throw new Error(`Invalid Veyro Voice Orb state: ${nextState}`);
            state = nextState;
            wantedMode = STATE_INDEX[nextState];
            if (reducedMotion?.matches) currentMode = wantedMode;
            if (nextState !== "listening") inputLevel = 0;
            if (nextState !== "speaking") outputLevel = 0;
            renderer.dataset.state = nextState;
            host.dataset.voiceState = nextState;
            requestDraw();
        }

        function setActive(nextActive) {
            active = nextActive === true;
            renderer.dataset.active = String(active);
            if (active) requestDraw();
            else stopDrawing();
        }

        function handleVisibility() {
            documentVisible = !document.hidden;
            if (documentVisible) requestDraw();
            else stopDrawing();
        }

        function handleReducedMotion() {
            stopDrawing();
            requestDraw();
        }

        function handleSystemTheme() {
            syncAppearance();
        }

        function handleAppearanceEvent() {
            syncAppearance();
        }

        if (!setupWebGL()) enableCanvasFallback();
        contextLostHandler = function (event) {
            event.preventDefault();
            stopDrawing();
            gl = null;
            program = null;
            texture = null;
            uniforms = null;
            enableCanvasFallback();
            requestDraw();
        };
        canvas.addEventListener("webglcontextlost", contextLostHandler, { once: true });
        document.addEventListener("visibilitychange", handleVisibility);
        global.addEventListener("veyro:appearance-changed", handleAppearanceEvent);
        reducedMotion?.addEventListener?.("change", handleReducedMotion);
        systemTheme?.addEventListener?.("change", handleSystemTheme);
        if (global.ResizeObserver) {
            resizeObserver = new ResizeObserver(() => { resize(); requestDraw(); });
            resizeObserver.observe(renderer);
        }
        if (global.IntersectionObserver) {
            intersectionObserver = new IntersectionObserver((entries) => {
                intersecting = entries[0]?.isIntersecting !== false;
                if (intersecting) requestDraw();
                else stopDrawing();
            }, { threshold: 0.01 });
            intersectionObserver.observe(host);
        }
        if (global.MutationObserver) {
            appearanceObserver = new MutationObserver(syncAppearance);
            appearanceObserver.observe(document.documentElement, {
                attributes: true,
                attributeFilter: ["data-theme", "data-theme-preference", "style"],
            });
        }

        syncAppearance();
        setState(state);
        setActive(active);

        return Object.freeze({
            element: renderer,
            setState,
            setActive,
            syncAppearance,
            setInputLevel(value) {
                inputLevel = clamp(value);
                if (state === "listening") requestDraw();
            },
            setOutputLevel(value) {
                outputLevel = clamp(value);
                if (state === "speaking") requestDraw();
            },
            snapshot() {
                return Object.freeze({
                    state,
                    active,
                    renderer: renderer.dataset.renderer,
                    reducedMotion: reducedMotion?.matches === true,
                    inputLevel,
                    outputLevel,
                    accent: renderer.style.getPropertyValue("--vy-orb-accent").trim(),
                    theme: renderer.dataset.theme,
                    framePending: animationFrame !== 0,
                });
            },
            destroy() {
                if (destroyed) return;
                destroyed = true;
                stopDrawing();
                resizeObserver?.disconnect();
                intersectionObserver?.disconnect();
                appearanceObserver?.disconnect();
                document.removeEventListener("visibilitychange", handleVisibility);
                global.removeEventListener("veyro:appearance-changed", handleAppearanceEvent);
                reducedMotion?.removeEventListener?.("change", handleReducedMotion);
                systemTheme?.removeEventListener?.("change", handleSystemTheme);
                canvas.removeEventListener("webglcontextlost", contextLostHandler);
                textureImage.removeEventListener("load", uploadTexture);
                try {
                    if (gl) {
                        if (texture) gl.deleteTexture(texture);
                        if (vertexBuffer) gl.deleteBuffer(vertexBuffer);
                        if (program) gl.deleteProgram(program);
                    }
                } catch (_error) { /* Context may already be lost. */ }
                gl = null;
                texture = null;
                vertexBuffer = null;
                program = null;
                uniforms = null;
                renderer.remove();
            },
        });
    }

    global.VeyroVoiceOrb = Object.freeze({
        create,
        states: STATES,
        version: "4.0-reactive-liquid",
    });
}(window));
