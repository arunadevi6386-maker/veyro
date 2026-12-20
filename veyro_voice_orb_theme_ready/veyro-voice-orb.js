/** Veyro Voice Orb: PREMIUM LIQUID MOTION v3.0 / THEME-READY
 * API: VeyroVoiceOrb.create(element,{assetBase,state}), setState, setInputLevel,
 * setOutputLevel, setAppearance, syncAppearance, connectInputStream, disconnectInput, useSimulatedOutput, destroy.
 * No provider calls. Does not connect microphone to output. Does not stop caller-owned mic tracks.
 */
(function(global){'use strict';
const STATES=['idle','listening','thinking','speaking','error'];
const clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,Number(v)||0));
const TAU=Math.PI*2;
const ACCENT={idle:[.49,.67,1],listening:[.23,.78,1],thinking:[.80,.48,1],speaking:[.31,.99,.85],error:[1,.32,.58]};
const VERT=`attribute vec2 aPos;varying vec2 uv;void main(){uv=(aPos+1.)*.5;gl_Position=vec4(aPos,0.,1.);}`;
const FRAG=`precision highp float;
varying vec2 uv;
uniform float uTime,uLevel,uMode,uMotion;
uniform vec3 uAccent,uUserAccent;
uniform float uThemeBlend,uLight;
uniform sampler2D uTex;
#define PI 3.14159265
float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1.,0.)),f.x),mix(hash(i+vec2(0.,1.)),hash(i+vec2(1.,1.)),f.x),f.y);}
float fbm(vec2 p){float f=0.,a=.5;for(int j=0;j<4;j++){f+=a*noise(p);p=p*2.06+vec2(1.32,-.56);a*=.5;}return f;}
mat2 rot(float a){float s=sin(a),c=cos(a);return mat2(c,-s,s,c);}
float bell(float x,float width){return exp(-x*x/width);}
void main(){
 vec2 p=(uv-.5)*2.;
 float d=length(p)/.672;
 float ang=atan(p.y,p.x);
 float listening=1.-smoothstep(.0,.8,abs(uMode-1.));
 float thinking=1.-smoothstep(.0,.8,abs(uMode-2.));
 float speaking=1.-smoothstep(.0,.8,abs(uMode-3.));
 float err=1.-smoothstep(.0,.8,abs(uMode-4.));
 vec3 themeAccent=mix(uAccent,uUserAccent,uThemeBlend*(1.-err*.80));
 float level=clamp(uLevel,0.,1.);
 float t=uTime*uMotion;
 float gentle=sin(t*1.0+.5)*.5+.5;
 float push=(listening*.7+speaking*1.1)*level;
 // Transparent, restrained bloom around the sphere.
 float outerGlow=exp(-pow((d-1.01)*6.6,2.))*.21+exp(-pow((d-1.0)*2.3,2.))*.035;
 vec3 outColor=mix(vec3(.16,.25,.85),themeAccent,.48);
 float shell=1.-smoothstep(.986,1.026,d);
 if(d<1.06){
   vec2 q=p/.672;
   // Advection inside the sphere is stronger in the middle and completely still on the rim.
   float center=1.-smoothstep(.64,.99,d);
   float twist=(.22*sin(t*.72)+.13*cos(q.y*3.8+t*.49))*(.32+thinking*.45);
   vec2 flow=rot(twist*center)*q;
   float n1=fbm(flow*2.2+vec2(t*.18,-t*.14));
   float n2=fbm(flow*3.4+vec2(-t*.13,t*.12)+n1*.45);
   vec2 current=vec2(sin(flow.y*5.2+t*.65+n1*4.2),cos(flow.x*4.3-t*.54+n2*3.5));
   float amplitude=(.036+.033*thinking+.042*push)*center;
   vec2 advect=flow+current*amplitude+vec2((n1-.5)*.055,(n2-.5)*.054)*center;
   vec2 texUV=.5+advect*.456;
   vec3 moving=texture2D(uTex,texUV).rgb;
   vec3 stable=texture2D(uTex,.5+q*.456).rgb;
   float stableRim=smoothstep(.68,.98,d);
   vec3 liquid=mix(moving,stable,stableRim);
   // Living light ribbons flow across the existing Veyro blue-violet liquid.
   float ribbonY=q.y+.22*sin(q.x*3.7+t*.38)+.28*(n1-.5);
   float line=sin((ribbonY+q.x*.16)*12.8-t*.87+n2*2.2);
   float silk=pow(.5+.5*line,18.);
   float silk2=pow(.5+.5*sin((q.y-q.x*.43)*16.3+t*1.1+n1*4.0),30.);
   float interior=(1.-smoothstep(.67,.95,d));
   vec3 accent=mix(vec3(.21,.86,1.),themeAccent,.46);
   liquid+=accent*silk*.29*interior*(.72+push*.85);
   liquid+=vec3(.78,.35,1.)*silk2*.11*interior;
   // A diffuse blue light slowly travels beneath the surface.
   vec2 beamCenter=vec2(-.35+.17*sin(t*.3),.37+.13*cos(t*.39));
   float beam=exp(-dot(q-beamCenter,q-beamCenter)*4.9);
   liquid+=vec3(.11,.17,.29)*beam;
   // Listening: delicate spreading pressure waves within the liquid.
   float ringPhase=fract(t*.36);
   float pressure=bell(d-(.12+ringPhase*.79),.00085)*(.42+.58*level)*listening;
   liquid+=vec3(.09,.61,.91)*pressure*.35*interior;
   // Speaking: interior brightness and dimensional movement track output energy.
   float voicePulse=(.25+.75*(sin(t*9.1)*.5+.5))*speaking*level;
   liquid+=themeAccent*(.10*voicePulse)*interior;
   // Thinking: a pair of drifting internal luminous nodes, not just outer rings.
   for(int i=0;i<2;i++){
      float a=t*(i==0?.52:-.39)+float(i)*3.14;
      vec2 pos=vec2(cos(a),sin(a*1.13))*(.34+float(i)*.13);
      float spark=exp(-dot(q-pos,q-pos)*105.);
      liquid+=mix(vec3(.3,.58,1.),vec3(1.,.39,.86),float(i))*spark*.26*thinking;
   }
   // Lens-light and three-dimensional volume; gloss is concentrated at upper left.
   float lens=bell((q.x+.49),.125)*bell((q.y-.59),.052);
   liquid+=vec3(.38,.44,.68)*lens*.29;
   float edge=bell(d-.969,.0029);
   float cyanSide=.5+.5*cos(ang-.12);
   vec3 rim=mix(vec3(.9,.28,1.),vec3(.15,.92,1.),cyanSide);
   float micro=bell(d-.915,.0065)*.35;
   liquid+=mix(rim,themeAccent,.25*uThemeBlend)*(edge*.64+micro*.13);
   float shade=.87+.13*smoothstep(.13,.9,d);
   liquid*=shade;
   liquid+=themeAccent*uLight*.024*interior;
   liquid=mix(liquid,liquid*vec3(1.15,.78,.9),err*.23);
   outColor=mix(outColor,liquid,shell);
 }
 // Faint outer halo remains transparent, never a visible square.
 float alpha=clamp(shell+outerGlow*(1.-shell),0.,1.);
 outColor+=themeAccent*outerGlow*(.2+.1*uLight);
 gl_FragColor=vec4(clamp(outColor,0.,1.),alpha);
}`;
function make(host,opt={}){
 if(!host||!host.appendChild)throw Error('Host element required');
 const root=document.createElement('div');root.className='vy-orb';root.innerHTML='<div class="vy-stage"><div class="vy-backlight"></div><canvas aria-hidden="true"></canvas></div>';
 root.setAttribute('role','img');host.appendChild(root);
 let canvas=root.querySelector('canvas');const stage=root.querySelector('.vy-stage');
 const reduced=global.matchMedia?.('(prefers-reduced-motion:reduce)');
 let state='idle',stateCurrent=0,stateWanted=0,modeLevel=0,levelCurrent=0;
 let input=0,output=0,manualInput=false,manualOutput=false;
 let themeAccent=[.49,.67,1],themeBlend=.32,themeLight=0,appearanceOverride=null;
 let themeWatcher=null,themeMq=null,themeChange=null;
 let audioCtx=null,audioSrc=null,analyser=null,ownAudio=false;
 let destroyFlag=false,visible=!document.hidden,animationId=0,last=0,time=0,observer=null;
 let gl=null,prog=null,texture=null,vertexBuffer=null,uniforms=null,fallback=null,img=new Image();
 const imagePath=opt.textureDataUrl||(opt.assetBase||'./').replace(/\/?$/,'/')+'orb-texture.png';
 img.decoding='async';img.src=imagePath;
 function shader(type,src){const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error('Orb shader: '+gl.getShaderInfoLog(s));return s;}
 function setupGL(){try{
   gl=canvas.getContext('webgl',{alpha:true,antialias:false,premultipliedAlpha:false,depth:false,stencil:false,preserveDrawingBuffer:false,powerPreference:'low-power'});
   if(!gl)return false;
   const v=shader(gl.VERTEX_SHADER,VERT),f=shader(gl.FRAGMENT_SHADER,FRAG);prog=gl.createProgram();gl.attachShader(prog,v);gl.attachShader(prog,f);gl.linkProgram(prog);gl.deleteShader(v);gl.deleteShader(f);
   if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error('Orb link: '+gl.getProgramInfoLog(prog));
   gl.useProgram(prog);
   vertexBuffer=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,vertexBuffer);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,-1,1,1,-1,1,1]),gl.STATIC_DRAW);
   const loc=gl.getAttribLocation(prog,'aPos');gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,2,gl.FLOAT,false,0,0);
   uniforms={t:gl.getUniformLocation(prog,'uTime'),level:gl.getUniformLocation(prog,'uLevel'),mode:gl.getUniformLocation(prog,'uMode'),motion:gl.getUniformLocation(prog,'uMotion'),accent:gl.getUniformLocation(prog,'uAccent'),userAccent:gl.getUniformLocation(prog,'uUserAccent'),themeBlend:gl.getUniformLocation(prog,'uThemeBlend'),light:gl.getUniformLocation(prog,'uLight'),tex:gl.getUniformLocation(prog,'uTex')};
   texture=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,texture);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
   gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([16,21,83,255]));
   gl.uniform1i(uniforms.tex,0);
   img.addEventListener('load',uploadTexture,{once:true});if(img.complete&&img.naturalWidth)uploadTexture();
   return true;
 }catch(err){console.warn('Veyro orb WebGL unavailable, using animated Canvas fallback',err?.message||err);gl=null;return false;}}
 function uploadTexture(){if(destroyFlag||!gl||!texture||!img.naturalWidth)return;gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,texture);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,img);}
 if(!setupGL()){const replacement=document.createElement('canvas');replacement.setAttribute('aria-hidden','true');canvas.replaceWith(replacement);canvas=replacement;fallback=canvas.getContext('2d',{alpha:true});}
 function resize(){const w=Math.max(1,Math.round(stage.clientWidth));const dpr=Math.min(global.devicePixelRatio||1,2);const n=Math.max(1,Math.round(w*dpr));if(canvas.width===n&&canvas.height===n)return;canvas.width=n;canvas.height=n;if(gl)gl.viewport(0,0,n,n);}
 function rgb(a){return `rgb(${Math.round(a[0]*255)},${Math.round(a[1]*255)},${Math.round(a[2]*255)})`;}
 // Normalize app-approved CSS color values via the browser parser (hex, rgb, hsl, oklch...).
 // This stays local and never reads any secret settings.
 function toRGB(value){
   if(typeof value!=='string'||!value.trim())return null;
   const p=document.createElement('span');p.style.color=value;p.style.position='absolute';p.style.visibility='hidden';root.appendChild(p);
   const css=global.getComputedStyle(p).color;p.remove();
   const rgbMatch=css.match(/^rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)/i);
   if(rgbMatch)return rgbMatch.slice(1,4).map(n=>clamp(Number(n)/255));
   const hex=css.match(/^#([0-9a-f]{6})$/i);
   if(hex)return [1,3,5].map(i=>parseInt(hex[1].slice(i-1,i+1),16)/255);
   // CSS Color 4 may serialize into color(srgb r g b / a).
   const srgb=css.match(/^color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)/i);
   if(srgb)return srgb.slice(1,4).map(Number).map(x=>clamp(x));
   // Modern Canvas can convert browser-supported CSS Color 4 formats (e.g. oklch) to sRGB.
   try{const sample=document.createElement('canvas');sample.width=sample.height=1;const ctx=sample.getContext('2d');
     if(ctx){ctx.fillStyle='#000000';ctx.fillStyle=css;ctx.fillRect(0,0,1,1);
       const px=ctx.getImageData(0,0,1,1).data;if(px[3])return [px[0]/255,px[1]/255,px[2]/255];}}
   catch(e){}
   return null;
 }
 function appearanceMode(){
   const explicit=appearanceOverride?.mode;
   if(explicit==='light'||explicit==='dark')return explicit;
   const a=[document.documentElement,document.body];
   for(const el of a){const v=(el?.getAttribute('data-theme')||el?.getAttribute('data-appearance')||'').toLowerCase();if(v.includes('light'))return 'light';if(v.includes('dark'))return 'dark';}
   return global.matchMedia?.('(prefers-color-scheme: light)')?.matches?'light':'dark';
 }
 function syncAppearance(){
   // Codex must bridge this component's CSS token to the app's authoritative Appearance preference.
   // Do not create a second persisted Appearance state inside the Orb.
   const cs=global.getComputedStyle(root);
   const specified=appearanceOverride?.accent||cs.getPropertyValue('--vy-orb-accent')||'#7b8cff';
   themeAccent=toRGB(specified)||[.49,.67,1];
   const mode=appearanceMode();themeLight=mode==='light'?1:0;
   themeBlend=clamp(Number(appearanceOverride?.strength??.38),.15,.65);
   root.dataset.theme=mode;
   const stateTint=ACCENT[state]||ACCENT.idle;
   const tint=state==='error'?.12:themeBlend;
   const mixed=stateTint.map((n,i)=>n*(1-tint)+themeAccent[i]*tint);
   root.style.setProperty('--vy-a',mixed.map(n=>Math.round(n*255)).join(','));
   if(reduced?.matches)start();
 }
 function setAppearance(next={}){if(next===null){appearanceOverride=null;}else{appearanceOverride={...(appearanceOverride||{}),...next};}syncAppearance();}

 function levelFromMic(){if(!analyser)return 0;const arr=new Uint8Array(analyser.fftSize);analyser.getByteTimeDomainData(arr);let s=0;for(let i=0;i<arr.length;i++){const k=(arr[i]-128)/128;s+=k*k;}return clamp(Math.sqrt(s/arr.length)*6.8);}
 function getAccent(){const a=ACCENT[STATES[Math.round(stateCurrent)]]||ACCENT.listening;const b=ACCENT[state]||a;const f=clamp(1.-Math.abs(stateWanted-stateCurrent));return a.map((x,i)=>x*(1.-f)+b[i]*f);}
 function drawFallback(){const c=fallback,w=canvas.width,m=w/2,r=w*.331;
    c.clearRect(0,0,w,w);c.save();c.translate(m,m);c.beginPath();c.arc(0,0,r,0,TAU);c.clip();
    const flow=Math.sin(time*.56)*.045+Math.sin(time*.37)*.016;
    c.rotate(flow);const scale=1.07+levelCurrent*.035+Math.sin(time*1.1)*.009;
    if(img.complete&&img.naturalWidth){c.save();c.scale(scale,scale);c.drawImage(img,-r,-r,r*2,r*2);c.restore();}
    else {const g=c.createRadialGradient(-r*.36,-r*.36,1,0,0,r);g.addColorStop(0,'#ca7cfa');g.addColorStop(.43,'#033fc5');g.addColorStop(1,'#151069');c.fillStyle=g;c.fillRect(-r,-r,r*2,r*2);}
    for(let i=0;i<5;i++){const t=time*(.58+i*.11),y=Math.sin(t+i*.9)*r*.55;
      c.beginPath();c.moveTo(-r,y);c.bezierCurveTo(-r*.27,y-r*.32*Math.sin(t),r*.2,y+r*.28*Math.cos(t),r,y*.6);
      c.lineWidth=r*.015;c.strokeStyle=`rgba(105,211,255,${.11+.13*levelCurrent})`;c.stroke();}
    c.restore();c.beginPath();c.arc(m,m,r,0,TAU);c.lineWidth=w*.006;c.strokeStyle=rgb((ACCENT[state]||ACCENT.idle).map((n,i)=>n*(1-themeBlend)+themeAccent[i]*themeBlend));c.globalAlpha=.65;c.stroke();c.globalAlpha=1;
 }
 function draw(now){if(destroyFlag||!visible)return;resize();const delta=Math.min(.06,Math.max(0,(now-last)/1000||.016));last=now;
   if(!reduced?.matches)time+=delta;
   const target=state==='listening'?(analyser&&!manualInput?levelFromMic():manualInput?input:.08+.05*Math.sin(time*2.4)):
      state==='speaking'?(manualOutput?output:.34+.19*Math.sin(time*7.2)+.12*Math.sin(time*13.2)):0;
   levelCurrent+=(clamp(target)-levelCurrent)*Math.min(1,delta*(target>levelCurrent?12:7));
   stateCurrent+=(stateWanted-stateCurrent)*Math.min(1,delta*4.7);
   const a=ACCENT[state],base=ACCENT[STATES[Math.max(0,Math.min(4,Math.floor(stateCurrent)))]]||a;
   const f=stateCurrent%1,accent=base.map((v,i)=>v+(ACCENT[STATES[Math.min(4,Math.floor(stateCurrent)+1)]][i]-v)*f);
   if(gl){gl.useProgram(prog);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,texture);
      gl.uniform1f(uniforms.t,time);gl.uniform1f(uniforms.level,levelCurrent);gl.uniform1f(uniforms.mode,stateCurrent);gl.uniform1f(uniforms.motion,reduced?.matches?0:1);gl.uniform3f(uniforms.accent,...accent);gl.uniform3f(uniforms.userAccent,...themeAccent);gl.uniform1f(uniforms.themeBlend,themeBlend);gl.uniform1f(uniforms.light,themeLight);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT);gl.drawArrays(gl.TRIANGLES,0,6);
   }else if(fallback)drawFallback();
   // Reduced motion renders one state frame instead of running an idle 60fps loop.
   if(!reduced?.matches)animationId=global.requestAnimationFrame(draw);else animationId=0;
 }
 function start(){if(!animationId&&!destroyFlag&&visible){last=0;animationId=global.requestAnimationFrame(draw);}}
 function stop(){if(animationId){global.cancelAnimationFrame(animationId);animationId=0;}}
 function setState(s){if(!STATES.includes(s))throw Error('Invalid voice state: '+s);state=s;stateWanted=STATES.indexOf(s);if(reduced?.matches)stateCurrent=stateWanted;root.dataset.state=s;root.setAttribute('aria-label','Veyro Voice '+s);if(s!=='listening')input=0;if(s!=='speaking')output=0;syncAppearance();if(reduced?.matches)start();}
 function connectInputStream(stream){disconnectInput();if(!stream)return;const AC=global.AudioContext||global.webkitAudioContext;if(!AC)return;
   audioCtx=new AC();ownAudio=true;audioSrc=audioCtx.createMediaStreamSource(stream);analyser=audioCtx.createAnalyser();analyser.fftSize=512;analyser.smoothingTimeConstant=.78;audioSrc.connect(analyser);manualInput=false;
 }
 function disconnectInput(){try{audioSrc?.disconnect()}catch(e){}try{analyser?.disconnect()}catch(e){}if(ownAudio&&audioCtx)audioCtx.close().catch(()=>{});audioSrc=null;analyser=null;audioCtx=null;ownAudio=false;}
 const vis=()=>{visible=!document.hidden;visible?start():stop();};document.addEventListener('visibilitychange',vis);
 // Appearance may change through a theme class, data attribute, or CSS token.
 // The production integration should also call syncAppearance() from its existing settings event.
 if(global.MutationObserver){themeWatcher=new MutationObserver(syncAppearance);for(const el of [document.documentElement,document.body]){if(el)themeWatcher.observe(el,{attributes:true,attributeFilter:['class','style','data-theme','data-appearance','data-accent']});}}
 themeMq=global.matchMedia?.('(prefers-color-scheme: light)');themeChange=()=>syncAppearance();themeMq?.addEventListener?.('change',themeChange);
 reduced?.addEventListener?.('change',()=>{stop();start();});
 global.addEventListener('veyro:appearance-changed',themeChange);
 canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();stop();gl=null;prog=null;texture=null;uniforms=null;const replacement=document.createElement('canvas');replacement.setAttribute('aria-hidden','true');canvas.replaceWith(replacement);canvas=replacement;fallback=canvas.getContext('2d',{alpha:true});start();},{once:true});

 if(global.ResizeObserver){observer=new ResizeObserver(resize);observer.observe(stage);}
 const api={element:root,setState,setAppearance,syncAppearance,setInputLevel(v){manualInput=true;input=clamp(v);},setOutputLevel(v){manualOutput=true;output=clamp(v);},useSimulatedOutput(){manualOutput=false;output=0;},connectInputStream,disconnectInput,
  destroy(){if(destroyFlag)return;destroyFlag=true;stop();disconnectInput();observer?.disconnect();try{if(gl){if(texture)gl.deleteTexture(texture);if(vertexBuffer)gl.deleteBuffer(vertexBuffer);if(prog)gl.deleteProgram(prog);}}catch(e){}gl=null;vertexBuffer=null;texture=null;prog=null;themeWatcher?.disconnect();themeMq?.removeEventListener?.('change',themeChange);global.removeEventListener('veyro:appearance-changed',themeChange);document.removeEventListener('visibilitychange',vis);root.remove();}};
 setState(opt.state||'idle');stateCurrent=stateWanted;if(opt.appearance)setAppearance(opt.appearance);else syncAppearance();start();return api;
}
global.VeyroVoiceOrb={create:make,version:'3.0-theme-ready-fluid'};
})(window);
