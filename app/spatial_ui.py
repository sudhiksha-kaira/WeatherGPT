import html, json, time
from datetime import datetime
from urllib.parse import quote
import requests
import streamlit as st

CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@400;600;800&display=swap');
.stApp{font-family:Sora,sans-serif;color:#fff;background:var(--sky)!important;background-attachment:fixed!important}
[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],header[data-testid="stHeader"]{display:none}
#wx-bg{position:fixed;inset:0;z-index:0;pointer-events:none}
[data-testid="stMain"]{position:relative;z-index:1;background:transparent}
.block-container{max-width:1100px!important;padding-top:2rem!important}
.stApp h1,.stApp h2,.stApp h3,.stApp p,.stApp label,[data-testid="stMetricValue"]{color:#fff}
.glass,.hero,.panel,.forecast-card,.ai-panel,.chat-user,.chat-ai,.alert-card,[data-testid="stMetric"],[data-testid="stExpander"],.st-key-search_location_panel{
 background:linear-gradient(145deg,#ffffff30,#ffffff0a 45%,#0a123055)!important;backdrop-filter:blur(20px) saturate(160%);border:1px solid #ffffff45;border-radius:26px;box-shadow:0 30px 60px #0007,inset 0 1px #fff8}
.glass,.hero,.panel,.forecast-card,.alert-card{padding:22px;transition:transform .15s;animation:rise .7s backwards}
@keyframes rise{from{opacity:0;translate:0 40px;scale:.96}}
.st-key-search_location_panel{padding:14px}
.stApp input{background:#fff!important;color:#10204a!important}
.stButton button,.stFormSubmitButton button{border-radius:99px;border:0;background:linear-gradient(120deg,#2563eb,#06b6d4);box-shadow:0 10px 25px #06b6d466}
.stButton button p,.stFormSubmitButton button p{font-weight:800}
.st-key-weather_navigation [role=radiogroup],.st-key-location_mode_panel [role=radiogroup]{justify-content:center;gap:10px}
.stRadio [role=radiogroup] label{padding:10px 22px;border-radius:99px;background:#ffffff1f;border:1px solid #fff4;backdrop-filter:blur(12px)}
.stRadio [role=radiogroup] label>div:first-child:not(:only-child){display:none}
.stRadio label:has(input:checked){background:#fff!important}.stRadio label:has(input:checked) p{color:#14225a!important}
.brand{display:flex;justify-content:flex-start;align-items:center;gap:14px}.brand-logo{font-size:30px}.brand-subtitle{display:none}.brand-name{font-size:24px;font-weight:800}
.welcome{text-align:center;padding:8vh 0 28px}.welcome h1{font-size:clamp(34px,5vw,60px);font-weight:800;text-shadow:0 8px 40px #000a}
.section-heading,.panel-title{font-size:22px;font-weight:800;margin:10px 0}
.hero{margin-bottom:18px;padding:34px}.place{font-size:28px;font-weight:800}
.weather-row{display:flex;align-items:center;justify-content:space-around;flex-wrap:wrap;gap:20px}
.big-icon{order:2;font-size:190px;line-height:1.2;filter:drop-shadow(0 35px 25px #0008) drop-shadow(0 0 45px #fff7);animation:bob 5s ease-in-out infinite}
@keyframes bob{50%{translate:0 -18px;rotate:5deg}}
.big-temp{font-size:clamp(90px,12vw,150px);font-weight:800;line-height:1.1;text-shadow:0 2px #dbe6ff,0 4px #b9c9f5,0 6px #93a8e0,0 18px 30px #0007}
.condition{font-size:30px;font-weight:600}
.metric{text-align:center}.metric-icon{font-size:42px;filter:drop-shadow(0 10px 8px #0007)}.metric-value,.panel h2{font-size:30px;font-weight:800}
.strip{display:flex;gap:12px;overflow-x:auto;padding:8px 2px}.strip>div{min-width:105px;text-align:center}
.alert-card{border-left:8px solid var(--c)!important;margin-bottom:12px;animation:pulse 2s infinite}
@keyframes pulse{50%{box-shadow:0 0 34px var(--c)}}
.chat-user{margin:12px 0 12px 18%;padding:16px}.chat-ai{margin:12px 18% 12px 0;padding:16px}
.orb{width:90px;height:90px;border-radius:50%;margin:8px auto;background:radial-gradient(circle at 35% 30%,#fff,#5ee7ff 30%,#7b4bdb 70%,#14104a);box-shadow:0 0 55px #5ee7ff;animation:bob 4s infinite}
.flash .glass,.flash .panel,.flash .hero{border-color:#fff!important;box-shadow:0 0 55px #bcd2ff}
#wx-demo{position:fixed;right:12px;bottom:12px;z-index:9999;font:12px Sora,sans-serif}
#wx-demo button{margin:2px;padding:7px 10px;border-radius:99px;border:1px solid #fff5;background:#0b1830cc;color:#fff;cursor:pointer}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
.cine{display:grid;grid-template-columns:1fr auto;gap:24px;align-items:center;min-height:330px;text-shadow:0 4px 24px #0008}
.cine h1{font-size:clamp(48px,7vw,96px);font-weight:800;line-height:1.05;letter-spacing:-.03em;padding:14px 0}
.pill{display:inline-block;margin-left:12px;padding:6px 18px;border:1px solid #fff6;border-radius:99px;background:#ffffff18}
.deg{font-size:clamp(120px,17vw,230px);font-weight:400;line-height:1;text-align:right}.wind{text-align:right;font-size:18px}
.wave{width:100%;overflow:visible;fill:#fff;text-anchor:middle;filter:drop-shadow(0 3px 8px #0009)}
@media(max-width:700px){.cine{grid-template-columns:1fr}.deg,.wind{text-align:left}}
html,[data-testid="stMain"]{scroll-behavior:smooth}
.block-container{max-width:1280px!important}

@keyframes reveal{from{opacity:0;translate:0 90px}}
[class*="st-key-sec_"] h2{scroll-margin-top:100px}
.topnav{position:fixed;top:14px;left:50%;transform:translateX(-50%);z-index:9999;display:flex;gap:4px;padding:6px;border-radius:99px;background:#0b1024b0;backdrop-filter:blur(16px);border:1px solid #fff3;white-space:nowrap}
.stApp .topnav a{color:#fff;text-decoration:none;padding:8px 18px;border-radius:99px;font-size:14px}
.stApp .topnav a:hover{background:#fff;color:#14225a}
@media(max-width:600px){.stApp .topnav a{padding:7px 8px;font-size:11px}}
[data-testid="stAlertContainer"]{background:#0b1830d0!important}[data-testid="stCaptionContainer"] p,[data-testid="stMetricLabel"] p{color:#e3ecff!important;opacity:1}[data-testid="stMetricValue"],[data-testid="stMetricValue"] *{color:#fff!important}
.brand,.time-pill{display:none!important}
.block-container{max-width:100%!important;padding:74px 6vw 0!important}
[class*="st-key-sec_"]{min-height:0;padding:24px 0;justify-content:flex-start}
.st-key-sec_overview{padding-top:0}[data-testid="stMain"] [data-testid="stVerticalBlock"]{gap:.7rem}.st-key-sec_overview [data-testid="stHeading"]{height:0;overflow:hidden;visibility:hidden;margin:0}.st-key-sec_overview [data-testid="stHeading"] h2{scroll-margin-top:100vh;padding:0}
.st-key-search_location_panel{padding:8px}
.cine{min-height:0;gap:10px}.cine h1{font-size:min(7vw,15vh);padding:0}.cine p{margin:0}
.deg{font-size:min(16vw,28vh)}.wind{font-size:15px}
.wave{height:32vh}
.glass,.panel,.forecast-card,[data-testid="stMetric"],[data-testid="stExpander"],.chat-ai{background:#0a1430a8!important}
.chat-ai{line-height:1.7}
[data-baseweb="input"],[data-baseweb="base-input"],[data-testid="stTextInputRootElement"]{border-color:#7fe7ff!important}
.stApp input{caret-color:#2563eb}
.stRadio label:has(input:checked)>div:first-child,.stRadio label:has(input:checked)>div>div:first-child:not(:has(p)){background:#2563eb!important}
[data-testid="InputInstructions"]{color:#475569!important}
</style>"""

SKY = {"snow":("#274b73","#6f9fc8","#dff4ff"),"welcome":("#090a2e","#3b2a8c","#0f7ea8"),"rain":("#141e3c","#31557c","#1d7a86"),"storm":("#07061a","#2c1c55","#3b4668"),
       "heat":("#b8325a","#f0692f","#f7b32b"),"night":("#030518","#171b5e","#4b2a7b"),"cloud":("#27417a","#5874b8","#b98ab0"),"clear":("#0b5ed7","#27a9e8","#f6a65a")}

JS = r"""
(()=>{const SKY=__SKY__;const live=__MODE__, D=document;
if(window.__wx){window.__wx(live);return}
let ci=0,idx=0,demo=null,mode=live,apply=()=>{};
window.__wx=m=>{mode=demo||m;apply()};
const s=D.createElement('script');s.src='https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js';
s.onload=()=>{const T=THREE,R=new T.WebGLRenderer({antialias:true,alpha:true});R.domElement.id='wx-bg';R.setPixelRatio(1);D.querySelector('.stApp').prepend(R.domElement);
const S=new T.Scene(),C=new T.PerspectiveCamera(60,1,.1,200);C.position.z=30;
const size=()=>{R.setSize(innerWidth,innerHeight);C.aspect=innerWidth/innerHeight;C.updateProjectionMatrix()};size();addEventListener('resize',size);
const c=D.createElement('canvas');c.width=c.height=64;const x=c.getContext('2d'),gr=x.createRadialGradient(32,32,0,32,32,32);gr.addColorStop(0,'#fff');gr.addColorStop(1,'#fff0');x.fillStyle=gr;x.fillRect(0,0,64,64);const tex=new T.CanvasTexture(c);
const rnd=n=>(Math.random()-.5)*n;
const sprite=(col,sc,op)=>{const p=new T.Sprite(new T.SpriteMaterial({map:tex,color:col,opacity:op,transparent:true,depthWrite:false}));p.scale.set(sc,sc*.6,1);S.add(p);return p};
const points=(n,col,sz)=>{const a=new Float32Array(n*3).map((_,i)=>rnd([90,60,40][i%3])),q=new T.BufferGeometry();q.setAttribute('position',new T.BufferAttribute(a,3));const p=new T.Points(q,new T.PointsMaterial({color:col,size:sz,map:tex,transparent:true,depthWrite:false}));S.add(p);return p};
const stars=points(500,0xffffff,.25),motes=points(250,0xffd27a,.6);
const snow=points(700,0xffffff,.4);
const clouds=[...Array(45)].map(()=>{const p=sprite(0xffffff,14+Math.random()*16,.18);p.position.set(rnd(90),4+rnd(30),rnd(20)-8);return p});
const N=1400,ra=new Float32Array(N*6),rg=new T.BufferGeometry();for(let i=0;i<N;i++){const X=rnd(90),Y=rnd(60),Z=rnd(30);ra.set([X,Y,Z,X-.35,Y-1.8,Z],i*6)}
rg.setAttribute('position',new T.BufferAttribute(ra,3));const rain=new T.LineSegments(rg,new T.LineBasicMaterial({color:0xa9cfff,transparent:true,opacity:.22}));S.add(rain);
const sun=sprite(0xffc14d,22,1),moon=new T.Mesh(new T.SphereGeometry(3,32,32),new T.MeshStandardMaterial({color:0xdfe6f5,roughness:1})),halo=sprite(0x9db8ff,14,.45);
const U={t:{value:0},a:{value:new T.Color()},b:{value:new T.Color()},cov:{value:.5}};
const bg=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({uniforms:U,depthTest:false,depthWrite:false,
vertexShader:'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}',
fragmentShader:`varying vec2 v;uniform float t,cov;uniform vec3 a,b;
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}
float m(vec2 p){float s=0.,k=.5;for(int i=0;i<6;i++){s+=k*n(p);p=p*2.03+17.;k*=.5;}return s;}
void main(){vec2 p=v*vec2(4.,3.);vec2 q=vec2(m(p+t*.03),m(p-t*.02+5.));float d=m(p+1.8*q+vec2(t*.04,0.));
vec3 c=mix(a,b,smoothstep(1.-cov,1.25-cov*.4,d));c=mix(c,mix(a,b,.4),.55);c*=.92+.16*m(p*2.+q*2.);
c*=1.-.3*pow(length(v-.5)*1.25,2.5);gl_FragColor=vec4(c,1.);}`}));bg.renderOrder=-10;bg.frustumCulled=false;S.add(bg);
const PAL={snow:['#3f6288','#e6f4ff',.55],welcome:['#050720','#3a2f8f',.36],rain:['#1c2733','#8595a6',.62],storm:['#17181c','#a39d98',.6],heat:['#a8461f','#ffd08a',.42],night:['#030615','#34406e',.42],cloud:['#3d4a5c','#c9ced6',.6],clear:['#1565c0','#e8f4ff',.3]};
const l=new T.DirectionalLight(0xffffff,1.1);l.position.set(-5,3,6);S.add(l,moon);
const rays=new T.Group(),flare=[sprite(0xff9d5c,4,.3),sprite(0x8fd8ff,2.5,.3)];for(let i=0;i<12;i++){const m=new T.Mesh(new T.PlaneGeometry(.8,45),new T.MeshBasicMaterial({color:0xffdf8a,transparent:true,opacity:.07,blending:T.AdditiveBlending,depthWrite:false}));m.rotation.z=i*Math.PI/12;rays.add(m)}S.add(rays);
const globe=new T.Group();globe.add(new T.Mesh(new T.SphereGeometry(10,36,24),new T.MeshBasicMaterial({color:0x4fc3ff,wireframe:true,transparent:true,opacity:.22})),new T.Mesh(new T.SphereGeometry(9.8,32,32),new T.MeshStandardMaterial({color:0x123a78,transparent:true,opacity:.75})));globe.position.set(0,-17,-6);globe.scale.setScalar(1.6);[12,13.6].forEach((r,i)=>{const o=new T.Mesh(new T.TorusGeometry(r,.04,8,120),new T.MeshBasicMaterial({color:i?0xff7ac6:0x6fe3ff,transparent:true,opacity:.7}));o.rotation.x=1.35+i*.15;globe.add(o)});S.add(globe);
apply=()=>{const cyc=['clear','rain','snow','night','heat'][ci%5],m=mode=='welcome'?cyc:mode,w=D.getElementById('wx-word');if(w)w.textContent={clear:'sunshine',rain:'rain',snow:'snow',night:'night sky',heat:'heat'}[cyc];pl=PAL[m],wet=m=='rain'||m=='storm',hot=m=='heat'||m=='clear';const k=SKY[m];D.querySelector('.stApp').style.setProperty('--sky',`radial-gradient(circle at 80% 15%,${k[2]},transparent 55%),linear-gradient(160deg,${k[0]},${k[1]})`);
snow.visible=m=='snow';rain.visible=wet;stars.visible=m=='night'||m=='welcome';globe.visible=false;motes.visible=m=='heat';
[sun,rays,...flare].forEach(o=>o.visible=hot);moon.visible=halo.visible=m=='night';
clouds.forEach((p,i)=>{p.visible=false;p.material.color.set(m=='storm'?0x3a4054:m=='rain'?0x71829c:0xffffff);p.material.opacity=wet?.55:m=='cloud'?.3:.1});
U.a.value.set(pl[0]);U.b.value.set(pl[1]);U.cov.value=pl[2]+idx*.05;U.a.value.offsetHSL(idx*.035,idx*.04,0);U.b.value.offsetHSL(-idx*.035,idx*.05,0);D.querySelector('.stApp').classList.toggle('wet',wet)};apply();
sun.position.set(18,11,-5);rays.position.copy(sun.position);moon.position.set(17,10,-2);halo.position.set(17,10,-3);flare[0].position.set(8,4,0);flare[1].position.set(1,0,3);
setInterval(()=>{if(mode=='welcome'){ci++;apply()}},3200);let next=2;const still=matchMedia('(prefers-reduced-motion: reduce)').matches;
const tick=t=>{t/=1000;if(!still){U.t.value=t*(1+idx*.5);clouds.forEach((p,i)=>{p.position.x+=.008+(i%5)*.004;if(p.position.x>50)p.position.x=-50});
if(rain.visible){for(let i=0;i<N*6;i+=3){ra[i+1]-=.9;ra[i]-=.17}for(let i=0;i<N*6;i+=6)if(ra[i+1]<-30){ra[i+1]+=60;ra[i+4]+=60;ra[i]+=11;ra[i+3]+=11}rg.attributes.position.needsUpdate=true}
snow.position.set(Math.sin(t*.6)*1.5,20-(t*(3+idx))%40,0);globe.rotation.y=t*.15;rays.rotation.z=t*.04;motes.position.set(Math.sin(t)*.8,(t*1.5)%8-4,0);stars.rotation.z=t*.005;
if(mode=='storm'&&t>next){next=t+4+Math.random()*5;const a=D.querySelector('.stApp');a.classList.add('flash');U.b.value.set('#eef2ff');setTimeout(()=>{a.classList.remove('flash')},140)}}
R.render(S,C);requestAnimationFrame(tick)};requestAnimationFrame(tick)};
D.head.appendChild(s);
const d=D.createElement('div');d.id='wx-demo';D.body.appendChild(d);
let open=false;const draw=()=>{d.innerHTML='';(open?['live','snow','rain','storm','heat','night','cloud','×']:['Demo weather']).forEach(n=>{const b=D.createElement('button');b.textContent=n;b.onclick=()=>{if(n=='Demo weather')open=true;else if(n=='×')open=false;else{demo=n=='live'?null:n;window.__wx(live0)}draw()};d.appendChild(b)})};
let live0=live;const set=window.__wx;window.__wx=m=>{if(m!==null)live0=m;set(live0)};draw();
D.addEventListener('scroll',()=>{let n=0;['forecast','alerts','assistant'].forEach((k,i)=>{const r=D.querySelector('.st-key-sec_'+k)?.getBoundingClientRect();if(r&&r.top<innerHeight/2&&r.bottom>innerHeight/2)n=i+1});
if(n!==idx){idx=n;apply()}},true);
const CARDS='.hero,.panel,.forecast-card,.glass,.alert-card,.chat-ai,.chat-user,.cine,.wave,[data-testid=stMetric],[data-testid=stExpander]';
const seen=new WeakSet(),reveal=()=>{if(still())return;D.querySelectorAll(CARDS+',[class*=st-key-sec_] h2,[class*=st-key-sec_] h3').forEach((el,i)=>{const r=el.getBoundingClientRect();
if(r.top>innerHeight)seen.delete(el);else if(!seen.has(el)&&r.top<innerHeight-30){seen.add(el);el.animate([{opacity:0,translate:(i%2?'60px':'-60px')+' 70px',scale:.85},{opacity:1,translate:'0 0',scale:1}],{duration:800,delay:(i%4)*90,easing:'cubic-bezier(.2,1.3,.4,1)',fill:'backwards'})}})};
const still=()=>matchMedia('(prefers-reduced-motion: reduce)').matches;
D.addEventListener('scroll',reveal,true);
let last;const clear=()=>{if(last){last.style.transform=last.style.boxShadow='';last.style.removeProperty('background-image')}};
D.addEventListener('pointermove',e=>{const k=e.target.closest(CARDS);if(last!==k)clear();last=k;if(!k||e.pointerType!='mouse'||still())return;
const r=k.getBoundingClientRect(),x=(e.clientX-r.left)/r.width,y=(e.clientY-r.top)/r.height,big=r.width>500?.4:1;
k.style.transition='transform .12s,box-shadow .2s';
k.style.transform=`perspective(800px) rotateX(${(.5-y)*16*big}deg) rotateY(${(x-.5)*16*big}deg) translateY(-8px) scale(${1+.04*big})`;
if(!k.matches('.cine,.wave')){k.style.boxShadow='0 30px 60px #0008,0 0 35px #7fe7ff88';k.style.setProperty('background-image',`radial-gradient(circle at ${x*100}% ${y*100}%,#ffffff40,transparent 60%)`,'important')}});
})();
"""

def weather_mode(w):
    if not w:
        return "welcome"
    c = w["condition"].lower()
    if "thunder" in c: return "storm"
    if "snow" in c or "sleet" in c or w["temperature"] <= 12: return "snow"
    if "rain" in c or "drizzle" in c: return "rain"
    if w["temperature"] >= 35: return "heat"
    # approximate local solar hour from longitude
    hour = (datetime.utcnow().hour + float(w.get("longitude") or 0) / 15) % 24
    if hour < 6 or hour >= 19: return "night"
    return "clear" if "clear" in c else "cloud"

def render(weather, page):
    hide = "" if not weather or page == "Overview" else "<style>.st-key-location_mode_panel,.st-key-search_location_panel{display:none}</style>"
    k = SKY[weather_mode(weather)]
    sky = f"<style>.stApp{{--sky:radial-gradient(circle at 80% 15%,{k[2]},transparent 55%),linear-gradient(160deg,{k[0]},{k[1]})}}</style>"
    st.markdown(CSS + sky + hide, unsafe_allow_html=True)
    if not weather:
        hour = datetime.now().hour
        hello = "Good Morning" if 5 <= hour < 12 else "Good Afternoon" if 12 <= hour < 17 else "Good Evening"
        orbit = "".join(f'<span style="animation-delay:-{i*2.4}s">{e}</span>' for i, e in enumerate(("☀️", "🌧️", "❄️", "⚡", "🌙")))
        title = "".join(f'<b style="animation-delay:{i*.08}s">{c}</b>' for i, c in enumerate("WeatherGPT"))
        st.markdown('''<style>.block-container{max-width:880px!important;padding-top:1vh!important}
.portal{position:relative;height:min(190px,28vh);display:grid;place-items:center}
.core{width:min(92px,13vh);aspect-ratio:1;border-radius:50%;background:conic-gradient(#ffd36e,#ff6a88,#7b5bff,#5ee7ff,#ffd36e);animation:spin 6s linear infinite,glow 3s ease-in-out infinite}
.portal span{position:absolute;font-size:30px;animation:orbit 12s linear infinite}
@keyframes orbit{from{transform:rotate(0) translateX(min(90px,12vh)) rotate(0) }25%{scale:1.4}to{transform:rotate(360deg) translateX(min(90px,12vh)) rotate(-360deg)}}
@keyframes spin{to{rotate:360deg}}@keyframes glow{50%{box-shadow:0 0 90px #ffb3d0}}
.welcome{padding:0 0 8px}.title{font-size:min(8vw,11vh);font-weight:800;line-height:1.1}
.title b{display:inline-block;animation:drop .9s cubic-bezier(.2,1.7,.4,1) backwards,wave 3s 1.5s ease-in-out infinite}
@keyframes drop{from{opacity:0;transform:translateY(-90px) rotateX(120deg)}}@keyframes wave{10%{translate:0 -9px}20%{translate:0 0}}
#wx-word{color:#ffe08a;font-weight:800}
.st-key-location_mode_panel,.st-key-search_location_panel{animation:rise .8s .7s backwards}</style>''' +
            f'<div class="welcome"><div class="portal"><div class="core"></div>{orbit}</div><div class="title">{title}</div>'
            f'<p>{hello}, Explorer. Ready to decode today’s <span id="wx-word">atmosphere</span>?</p></div>', unsafe_allow_html=True)
    code = JS.replace('__MODE__', json.dumps(weather_mode(weather))).replace('__SKY__', json.dumps(SKY))
    # encoded because Streamlit's sanitiser silently drops scripts containing "<"
    st.html(f'<script>/*{time.time()}*/eval(decodeURIComponent("{quote(code)}"))</script>', unsafe_allow_javascript=True)

@st.cache_data(ttl=900, show_spinner=False)
def _air(lat, lon):
    try:
        r = requests.get("https://air-quality-api.open-meteo.com/v1/air-quality",
                         params={"latitude": lat, "longitude": lon, "current": "us_aqi,uv_index"}, timeout=6)
        r.raise_for_status()
        return r.json().get("current", {})
    except (requests.RequestException, ValueError):
        return {}

def overview_extras(w, forecast):
    air = _air(w["latitude"], w["longitude"])
    rain = max((x["rain_probability"] for x in forecast[:8]), default=None)
    tip = "" if rain is None else (" Carry an umbrella." if rain >= .5 else " Rain looks unlikely to disrupt plans.")
    st.markdown(f'<div class="glass"><b>Today at a glance</b><br>{html.escape(w["condition"].capitalize())}, feeling like {w["feels_like"]:.0f}°C.{tip}</div><br>', unsafe_allow_html=True)
    for col, label, key in zip(st.columns(2), ("UV index", "Air quality (US AQI)"), ("uv_index", "us_aqi")):
        v = air.get(key)
        col.markdown(f'<div class="panel">{label}<h2>{"Unavailable" if v is None else v}</h2></div>', unsafe_allow_html=True)

def _chart(values, labels, colour, title):
    lo, hi = min(values), max(values)
    pts = [(30 + i * 740 / max(len(values) - 1, 1), 140 - (v - lo) / ((hi - lo) or 1) * 100) for i, v in enumerate(values)]
    line = " ".join(f"{a:.0f},{b:.0f}" for a, b in pts)
    marks = "".join(f'<circle cx="{a:.0f}" cy="{b:.0f}" r="5" fill="{colour}"/><text x="{a:.0f}" y="{b-12:.0f}">{v:.0f}</text><text x="{a:.0f}" y="172">{l}</text>' for (a, b), v, l in zip(pts, values, labels))
    st.markdown(f'<div class="glass">{title}<svg viewBox="0 0 800 180" width="100%" fill="#eef6ff" font-size="13" text-anchor="middle"><polyline points="{line}" fill="none" stroke="{colour}" stroke-width="4" style="filter:drop-shadow(0 0 7px {colour})"/>{marks}</svg></div><br>', unsafe_allow_html=True)

def forecast_view(forecast, icon):
    if not forecast:
        st.info("No forecast is available for this location.")
        return
    when = lambda x: datetime.fromisoformat(str(x["datetime"]))
    near = forecast[:8]
    st.subheader("Next 24 hours (3-hour steps, UTC)")
    st.markdown('<div class="strip">' + "".join(f'<div class="forecast-card">{when(x):%H:%M}<h2>{icon(x["condition"])}</h2>{x["temperature"]:.0f}°C</div>' for x in near) + '</div>', unsafe_allow_html=True)
    labels = [f"{when(x):%H:%M}" for x in near]
    _chart([x["temperature"] for x in near], labels, "#ffb84d", "Temperature (°C)")
    _chart([x["rain_probability"] * 100 for x in near], labels, "#5ee7ff", "Chance of rain (%)")
    st.subheader("Daily outlook")
    days = {}
    for x in forecast:
        days.setdefault(when(x).date(), []).append(x)
    for day, items in days.items():
        t = [x["temperature"] for x in items]
        with st.expander(f"{day:%a %d %b}  {icon(items[len(items)//2]['condition'])}  {min(t):.0f}° to {max(t):.0f}°C"):
            for x in items:
                st.write(f"{when(x):%H:%M} · {x['temperature']:.0f}°C · {x['condition']} · {x['rain_probability']*100:.0f}% rain · {x['humidity']}% humidity · {x['wind_speed']} m/s")

def cinematic(w, forecast, location, icon):
    uv = _air(w["latitude"], w["longitude"]).get("uv_index")
    badge = "" if uv is None else f'<span class="pill">UV index {uv:.0f}</span>'
    st.markdown(f'<div class="cine"><div><div>📍 {html.escape(location)}{badge}</div><h1>{html.escape(w["condition"].title())}</h1>'
                f'<p>Feels like {w["feels_like"]:.0f}°C with {w["humidity"]}% humidity.</p></div>'
                f'<div><div class="deg">{w["temperature"]:.0f}°</div><div class="wind">Wind {w["wind_speed"]*3.6:.0f} km/h</div></div></div>', unsafe_allow_html=True)
    days = {}
    for x in forecast:
        days.setdefault(datetime.fromisoformat(str(x["datetime"])).date(), []).append(x)
    days = list(days.items())[:5]
    if not days:
        return
    ys = [190, 165, 195, 172, 188]
    pts = [(100 + i * 200, ys[i]) for i in range(len(days))]
    path = f"M-20 205 C40 205 50 {pts[0][1]} {pts[0][0]} {pts[0][1]}"
    for (a, b), (c, d) in zip(pts, pts[1:]):
        path += f" C{a+100} {b} {c-100} {d} {c} {d}"
    path += f" S{pts[-1][0]+80} {pts[-1][1]-30} 1020 {pts[-1][1]-30}"
    nodes = ""
    for (cx, cy), (day, items) in zip(pts, days):
        high = max(x["temperature"] for x in items)
        nodes += (f'<text x="{cx}" y="{cy-108}" font-size="15">{day:%A}</text><text x="{cx}" y="{cy-58}" font-size="46">{high:.0f}°</text>'
                  f'<line x1="{cx}" y1="{cy-44}" x2="{cx}" y2="{cy-28}" stroke="#fff8"/><circle cx="{cx}" cy="{cy}" r="28" fill="#222a" stroke="#fff9"/>'
                  f'<text x="{cx}" y="{cy+8}" font-size="24">{icon(items[len(items)//2]["condition"])}</text>')
    st.markdown(f'<svg class="wave" viewBox="0 0 1000 235"><path d="{path}" fill="none" stroke="#fff" stroke-width="3"/>{nodes}</svg>', unsafe_allow_html=True)
