/* Science in Perspective — scroll-driven editorial sculptures. Three.js is shared with the hero. */
(function(){
 'use strict';
 const root=document.getElementById('sip-home-r1');
 if(!root||typeof THREE==='undefined')return;
 const panels=[...root.querySelectorAll('.exhibit-panel[data-scene]')];
 if(!panels.length)return;
 const reduced=matchMedia('(prefers-reduced-motion: reduce)');
 const clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),smooth=x=>x*x*(3-2*x),rad=x=>x*Math.PI/180;
 const state=new WeakMap();
 const canvases=panels.map(panel=>{
  const c=document.createElement('canvas');c.className='exhibit-live';c.width=1024;c.height=448;c.setAttribute('aria-hidden','true');
  panel.querySelector('.exhibit-media').append(c);return c;
 });
 let pending=false,last=0,renderer,env,scenes=new Map(),unavailable=false;
 const V=(x,y,z)=>new THREE.Vector3(x,z,-y); // Blender coordinates -> Three Y-up.
 const material=(c,metalness,roughness)=>new THREE.MeshStandardMaterial({color:c,metalness,roughness,envMapIntensity:.9});
 function mesh(g,m,x=0,y=0,z=0){
   const o=new THREE.Mesh(g,m);o.position.copy(V(x,y,z));o.castShadow=true;o.receiveShadow=true;return o;
 }
 function studio(kind,eye,target,scale){
   const scene=new THREE.Scene();scene.environment=env;
   const span=scale*1.36*(kind==='research'?1.0:1.065);
   const camera=new THREE.OrthographicCamera(-span/2,span/2,span*504/1152/2,-span*504/1152/2,.1,100);
   camera.position.copy(V(...eye));camera.lookAt(V(...target));camera.updateMatrixWorld();
   const right=new THREE.Vector3(1,0,0).applyQuaternion(camera.quaternion);
   camera.position.addScaledVector(right,-scale*.29);camera.updateMatrixWorld();
   const surface=new THREE.MeshStandardMaterial({color:'#676b70',metalness:0,roughness:.88,envMapIntensity:.42});
   surface.onBeforeCompile=shader=>{
      shader.vertexShader=shader.vertexShader.replace('#include <common>','#include <common>\nvarying vec2 vStudioPosition;').replace('#include <begin_vertex>','#include <begin_vertex>\nvStudioPosition=position.xy;');
      shader.fragmentShader=shader.fragmentShader.replace('#include <common>','#include <common>\nvarying vec2 vStudioPosition;').replace('#include <color_fragment>', '#include <color_fragment>\nfloat glow=exp(-dot(vStudioPosition-vec2(-3.0,-2.0),vStudioPosition-vec2(-3.0,-2.0))/70.0);\ndiffuseColor.rgb*=0.72+0.40*glow;');
   };
   const plane=new THREE.Mesh(new THREE.PlaneGeometry(200,200),surface);plane.rotation.x=-Math.PI/2;plane.position.y=-.05;plane.receiveShadow=true;scene.add(plane);
   const key=new THREE.DirectionalLight('#f9fbff',2.0);key.position.copy(V(-3.9,-4,7.3));key.target.position.set(0,.6,0);
   key.castShadow=true;key.shadow.mapSize.set(512,512);key.shadow.camera.left=-5;key.shadow.camera.right=5;key.shadow.camera.top=5;key.shadow.camera.bottom=-5;key.shadow.camera.near=.2;key.shadow.camera.far=24;key.shadow.normalBias=.018;key.shadow.bias=-.0001;key.shadow.radius=6;key.shadow.blurSamples=8;scene.add(key,key.target);
   // A neutral reflection enclosure softens metal highlights; only the studio key casts shadows.
   const ambient=new THREE.AmbientLight('#dce4ee',.36);scene.add(ambient);
   return {scene,camera,surface,key,animate:null};
 }
 const sphereGeom=new THREE.SphereGeometry(1,40,24);
 function sphere(scene,m,xyz,r){
   const o=mesh(sphereGeom,m,...xyz);o.scale.setScalar(r);scene.add(o);return o;
 }
 function lookNormal(o,n){o.quaternion.setFromUnitVectors(new THREE.Vector3(0,0,1),V(...n).normalize())}
 function makeExistence(){
   const S=studio('existence',[5.5,-9.2,4.4],[0,0,1.5],6.3);
   const metal=material('#b9c3c8',.76,.3),graphite=material('#737d87',.73,.3),mint=material('#5EE6A8',.3,.32);
   const ball=sphere(S.scene,metal,[.38,.18,1.58],.75);
   const front=new THREE.Group(), back=new THREE.Group();
   const frontRing=new THREE.Mesh(new THREE.TorusGeometry(1.47,.037,14,96),metal);frontRing.castShadow=true;front.add(frontRing);
   const backRing=new THREE.Mesh(new THREE.TorusGeometry(1.28,.038,14,96),graphite);backRing.castShadow=true;back.add(backRing);
   // Thin transparent optical plate; the ring, lens and calibration point move as a single physical assembly.
   const optical=new THREE.MeshPhysicalMaterial({color:'#daeae5',metalness:0,roughness:.11,transmission:.91,thickness:.095,ior:1.43,transparent:false,envMapIntensity:.6});
   const lens=new THREE.Mesh(new THREE.CylinderGeometry(1.42,1.42,.085,96,1),optical);lens.rotation.x=Math.PI/2;lens.castShadow=false;front.add(lens);
   const pin=new THREE.Mesh(sphereGeom,mint);pin.scale.setScalar(.078);pin.position.set(-1.46,0,.055);front.add(pin);
   S.scene.add(front,back);
   S.animate=t=>{
     const e=smooth(t);
     // Two distinct viewing planes trade orientation while the observed sphere shifts between them.
     front.position.copy(V(-.26-.40*e,-.98+.26*e,1.63+.18*Math.sin(Math.PI*e)));
     lookNormal(front,[.37-.94*e,-.93,.05+.27*e]);
     back.position.copy(V(.51+.35*e,1.02-.22*e,1.69-.08*e));
     lookNormal(back,[-.31+1.07*e,-.95,-.02-.15*e]);
     ball.position.copy(V(.38-.65*e,.18+.26*e,1.58+.25*Math.sin(Math.PI*e)));
   };return S;
 }
 function roundedTile(){
   const half=.23,r=.035,shape=new THREE.Shape();
   shape.moveTo(-half+r,-half);shape.lineTo(half-r,-half);shape.quadraticCurveTo(half,-half,half,-half+r);
   shape.lineTo(half,half-r);shape.quadraticCurveTo(half,half,half-r,half);
   shape.lineTo(-half+r,half);shape.quadraticCurveTo(-half,half,-half,half-r);
   shape.lineTo(-half,-half+r);shape.quadraticCurveTo(-half,-half,-half+r,-half);
   const geo=new THREE.ExtrudeGeometry(shape,{depth:.14,bevelEnabled:true,bevelThickness:.023,bevelSize:.018,bevelSegments:3,curveSegments:5,steps:1});
   geo.translate(0,0,-.07);geo.rotateX(-Math.PI/2);return geo;
 }
 function makeSoftware(){
   const S=studio('software',[5,-8,7],[0,0,.25],6.15);
   const mats=['#4A5058','#89939B','#262A30','#5EE6A8'].map((c,i)=>material(c,i===3?.32:.56,.34));
   const geo=roundedTile(),tiles=[],bits=new Set(['1,2','2,4','3,1','4,3','5,5','7,2','0,4','6,0','3,4']);
   for(let i=0;i<8;i++)for(let j=0;j<6;j++){
    const chosen=bits.has(i+','+j),lift=(i===4&&j===3),base=lift?.46:.12;
    const o=mesh(geo,mats[chosen?3:(3*i+7*j+i*j)%3],(i-3.5)*.53,(j-2.5)*.53,base);
    S.scene.add(o);tiles.push({o,i,j,chosen,base});
   }
   S.animate=t=>{
     const e=smooth(t);
     for(const {o,i,j,chosen,base} of tiles){
      // Rows alternate their lateral offset, opening the encoded array into a stepped lattice.
      // Mint tiles emerge at staggered heights rather than merely scaling as one image.
      const x=(i-3.5)*(.53-.012*e)+(j%2===0?-.29:.29)*e;
      const y=(j-2.5)*(.53+.055*e);
      const wave=chosen ? .36+.35*(.5+.5*Math.sin(i*.9+j*.8)) : .035*Math.sin((i+j)*.9)*e;
      const z=base+(chosen?wave*e:wave);
      o.position.copy(V(x,y,z));
      o.rotation.y=(j%2===0?-1:1)*rad(3)*e;
     }
   };return S;
 }
 function random(seed){let a=seed>>>0;return()=>{a+=0x6D2B79F5;let t=a;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return((t^t>>>14)>>>0)/4294967296}}
 function makeResearch(){
   const S=studio('research',[5,-9.5,6.5],[0,0,.4],6.3);
   const graphite=material('#4A5058',.63,.34),silver=material('#A8B0B7',.66,.32),mint=material('#5EE6A8',.32,.29);
   const rand=random(28), groups=[[-1.48,-.55,1.10,20],[1.27,-.42,.85,17],[.05,1.15,.78,14]], spheres=[];
   groups.forEach(([cx,cy,rr,n],gi)=>{
     for(let i=0;i<n;i++){
       const a=i*2.399963+gi*.9, rr0=rr*Math.sqrt((i+.6)/n),x=cx+Math.cos(a)*rr0,y=cy+Math.sin(a)*rr0*.85;
       const r=.073+rand()*.053,z=.13+rand()*.37+Math.max(0,1-rr0/rr)*.30+r;
       const m=(i+gi*3)%7===0?mint:i%3?graphite:silver;
       const o=sphere(S.scene,m,[x,y,z],r);
       // Each point retains its radius, material and identity as it finds a new position.
       const ringAngle=2*Math.PI*i/n+gi*.55, cx2=[-1.43,1.18,.0][gi],cy2=[-.68,-.60,1.08][gi],rr2=[.81,.7,.63][gi];
       const end=[cx2+Math.cos(ringAngle)*rr2,cy2+Math.sin(ringAngle)*rr2,.17+r+(i%3)*.10];
       spheres.push({o,x,y,z,end,gi,i});
     }
   });
   S.animate=t=>{
     const e=smooth(t);
     for(const {o,x,y,z,end,gi,i} of spheres){
       const lift=Math.sin(Math.PI*e)*(.12+.12*Math.sin(i*1.3+gi));
       o.position.copy(V(x+(end[0]-x)*e,y+(end[1]-y)*e,z+(end[2]-z)*e+lift));
     }
   };return S;
 }
 function init(){
   if(renderer||unavailable)return !!renderer;
   try{
     if(!window.THREE)throw Error('Three.js unavailable');
     renderer=new THREE.WebGLRenderer({antialias:true,alpha:false,preserveDrawingBuffer:false,powerPreference:'low-power'});
     renderer.setSize(1024,448,false);renderer.outputColorSpace=THREE.SRGBColorSpace;
     renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.08;
     renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.VSMShadowMap;
     const c=document.createElement('canvas');c.width=1024;c.height=512;const ctx=c.getContext('2d');
     const grad=ctx.createLinearGradient(0,0,0,512);grad.addColorStop(0,'#929ba5');grad.addColorStop(.46,'#454b54');grad.addColorStop(1,'#25282d');ctx.fillStyle=grad;ctx.fillRect(0,0,1024,512);
     ctx.fillStyle='#f8faff';ctx.fillRect(110,43,350,175);ctx.fillStyle='#b3c0cb';ctx.fillRect(690,110,100,130);
     const tex=new THREE.CanvasTexture(c);tex.mapping=THREE.EquirectangularReflectionMapping;tex.colorSpace=THREE.SRGBColorSpace;
     const pmrem=new THREE.PMREMGenerator(renderer);env=pmrem.fromEquirectangular(tex).texture;pmrem.dispose();tex.dispose();
     scenes=new Map();
     renderer.domElement.addEventListener('webglcontextlost',e=>{e.preventDefault();unavailable=true;renderer=null;panels.forEach(p=>p.classList.remove('exhibit-live-ready'))});
     return true;
   }catch(e){console.warn('Editorial 3D fallback',e);unavailable=true;renderer=null;return false}
 }

 function paint(i,t){
  const panel=panels[i],kind=panel.dataset.scene;
  if(!scenes.has(kind))scenes.set(kind,kind==='existence'?makeExistence():kind==='software'?makeSoftware():makeResearch());
  const S=scenes.get(kind),c=canvases[i],dark=document.body.classList.contains('quarto-dark');
  S.surface.color.set(dark?'#282d33':'#c4c8cc');S.key.intensity=dark?1.9:2.0;
  S.animate(t);renderer.render(S.scene,S.camera);
  const ctx=c.getContext('2d');ctx.clearRect(0,0,c.width,c.height);ctx.drawImage(renderer.domElement,0,0);
  panel.classList.add('exhibit-live-ready');panel.dataset.progress=t.toFixed(3);
 }
 function draw(now){
  pending=false;if(document.hidden){last=0;return}
  const dt=last?Math.min(.18,Math.max(.001,(now-last)/1000)):1/60;last=now;
  const header=Math.max(0,document.getElementById('quarto-header')?.getBoundingClientRect().bottom||0);
  const center=(header+innerHeight)/2;let unsettled=false;
  for(let i=0;i<panels.length;i++){
   const panel=panels[i],r=panel.getBoundingClientRect(),visible=r.bottom>header&&r.top<innerHeight;
   if(reduced.matches||unavailable){panel.classList.remove('exhibit-live-ready');delete panel.dataset.stamp;state.delete(panel);continue}
   const p=clamp((center-r.top-r.height/2)/(innerHeight*.53),-1,1),target=clamp((p+1)/2,0,1);
   let q=state.has(panel)?state.get(panel):target;
   if(!visible)q=target;else{
    const d=target-q,limit=.44*dt;
    q+=clamp(d*(1-Math.exp(-dt/.24)),-limit,limit);
    if(Math.abs(d)<.0011)q=target;else unsettled=true;
   }
   state.set(panel,q);if(!visible)continue;
   if(!init())continue;
   const stamp=(document.body.classList.contains('quarto-dark')?'dark':'light')+'|'+q.toFixed(3);
   if(panel.dataset.stamp!==stamp||!panel.classList.contains('exhibit-live-ready')){
    try{paint(i,clamp(q,0,1));panel.dataset.stamp=stamp}
    catch(e){console.warn('Editorial 3D fallback',e);unavailable=true;renderer=null;panels.forEach(p=>p.classList.remove('exhibit-live-ready'))}
   }
  }
  if(unsettled&&!unavailable&&!reduced.matches)queue();else last=0;
 }
 function queue(){if(!pending&&!document.hidden){pending=true;requestAnimationFrame(draw)}}
 addEventListener('scroll',queue,{passive:true});addEventListener('resize',queue,{passive:true});
 new ResizeObserver(queue).observe(root);reduced.addEventListener('change',queue);
 new MutationObserver(queue).observe(document.body,{attributes:true,attributeFilter:['class']});
 document.addEventListener('visibilitychange',queue);
 queue();
})();
