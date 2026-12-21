
(function(){
  const root=document.getElementById('sip-home-r1');
  if(!root || typeof THREE==='undefined')return;
  root.dataset.mode=document.body.classList.contains('quarto-dark')?'dark':'light';
  const variants=[
    {ratio:1.13,r:.79,yaws:[24,24,24,24],tilts:[0,0,0,0],depths:[-.75,-.25,.25,.75],name:'Profundidad'}
  ];
  const cards=[...root.querySelectorAll('[data-sip-variant]')];
  const status=root.querySelector('#sip-3d-status');
  const play=root.querySelector('#sip-animate');
  let active=-1,renderer,scene,camera,sculpture,title,ground,light,materials,frameID,last=0,turn=0,playing=false,observer,resizeObs;
  const metalTone={low:{value:.065},high:{value:.265},enabled:{value:1}};
  const reduced=window.matchMedia('(prefers-reduced-motion: reduce)');
  const rad=a=>a*Math.PI/180;

  // A large reflected softbox and a neutral studio enclosure supply realistic metal reflections.
  const envCanvas=document.createElement('canvas');envCanvas.width=1024;envCanvas.height=512;
  const ec=envCanvas.getContext('2d');
  ec.fillStyle='#22252a';ec.fillRect(0,0,1024,512);
  const g=ec.createLinearGradient(0,0,0,512);g.addColorStop(0,'#686d75');g.addColorStop(.46,'#292c31');g.addColorStop(1,'#101216');ec.fillStyle=g;ec.fillRect(0,0,1024,512);
  ec.fillStyle='#f1f4f6';ec.fillRect(100,52,337,209);
  const envTex=new THREE.CanvasTexture(envCanvas);envTex.mapping=THREE.EquirectangularReflectionMapping;envTex.colorSpace=THREE.SRGBColorSpace;
  function box(w,h,d,material,x,y,z=0){
    const geo=new THREE.BoxGeometry(w,h,d);
    const mesh=new THREE.Mesh(geo,material);
    mesh.position.set(x,y,z);mesh.castShadow=true;mesh.receiveShadow=true;
    return mesh;
  }
  function makeFrame(height,ratio,thickness){
    const w=height/ratio,t=thickness,depth=t*1.45;
    const f=new THREE.Group();
    const split=height*.24;
    // Real rectangular solids: 4 continuous frame sides with mint lower inserts.
    f.add(box(w+t,t,depth,materials.metal,0,height/2,0));
    f.add(box(w+t,t,depth,materials.mint,0,-height/2,0));
    for(const s of [-1,1]){
      f.add(box(t,height-split,depth,materials.metal,s*w/2,split/2,0));
      f.add(box(t,split,depth,materials.mint,s*w/2,-height/2+split/2,0));
    }
    return f;
  }
  function rebuild(idx){
    if(sculpture){
      scene.remove(sculpture);
      sculpture.traverse(x=>{if(x.isMesh)x.geometry.dispose()});
    }
    sculpture=new THREE.Group();
    const p=variants[idx],base=4.02;
    for(let i=0;i<4;i++){
      const f=makeFrame(base*Math.pow(p.r,i),p.ratio,.042);
      f.rotation.y=rad(p.yaws[i]);
      f.rotation.z=rad(p.tilts[i]);
      f.position.z=p.depths[i];
      // Subtle offset on the depth axis is balanced around the geometric center.
      sculpture.add(f);
    }
    sculpture.position.set(0,.18,0);
    sculpture.rotation.y=turn;
    scene.add(sculpture);
  }
  function createTitle(){
    const c=document.createElement('canvas');c.width=2048;c.height=400;
    const ctx=c.getContext('2d');
    const white=root.dataset.mode==='dark'?'#F5F5F7':'#1E2023';
    const fontSize=300;
    ctx.font='700 '+fontSize+'px Manrope, Arial, sans-serif';
    const main='Perspective',dot='.';
    const chars=[...main+dot], widths=chars.map(ch=>ctx.measureText(ch).width);
    const tracking=-fontSize*.045;
    const full=widths.reduce((a,b)=>a+b,0)+tracking*(chars.length-1);
    const factor=1980/full;
    const m=ctx.measureText(main);
    ctx.save();ctx.translate((2048-full*factor)/2,200+(m.actualBoundingBoxAscent-m.actualBoundingBoxDescent)/2*factor);ctx.scale(factor,factor);
    ctx.textBaseline='alphabetic';
    let x=0;
    chars.forEach((ch,i)=>{ctx.fillStyle=ch==='.'?'#5EE6A8':white;ctx.fillText(ch,x,0);x+=widths[i]+tracking});
    ctx.restore();
    const tex=new THREE.CanvasTexture(c);tex.colorSpace=THREE.SRGBColorSpace;tex.anisotropy=8;
    if(title){scene.remove(title);title.geometry.dispose();title.material.map.dispose();title.material.dispose()}
    const mat=new THREE.MeshBasicMaterial({map:tex,transparent:true,alphaTest:.012,depthTest:true,depthWrite:false,toneMapped:false});
    title=new THREE.Mesh(new THREE.PlaneGeometry(1,1),mat);
    title.position.set(0,.18,0);
    title.quaternion.copy(camera.quaternion);
    title.renderOrder=10;
    scene.add(title);
    fitTitle();
  }
  function fitTitle(){
    if(!title||active<0)return;
    const stage=cards[active].querySelector('.sip-stage');
    const distance=camera.position.distanceTo(title.position);
    const wh=2*Math.tan(rad(camera.fov/2))*distance;
    const ww=wh*camera.aspect;
    title.scale.set(ww*.97,ww*.97*400/2048,1);
  }
  function setTheme(){
    if(!renderer)return;
    const dark=root.dataset.mode==='dark';
    materials.metal.color.set(dark?'#939ba4':'#8e969e');
    materials.metal.roughness=dark?.49:.53;
    materials.metal.metalness=dark?.60:.46;
    materials.metal.envMapIntensity=dark?.72:.62;
    metalTone.low.value=dark?.065:.145;
    metalTone.high.value=dark?.265:.46;
    materials.mint.color.set('#5EE6A8');
    materials.mint.roughness=.32;
    materials.mint.metalness=.22;
    ground.material.opacity=dark?.58:.30;
    renderer.toneMappingExposure=dark?1.08:1.16;
    createTitle();
    render();
  }
  function render(){
    if(renderer&&scene&&camera){renderer.render(scene,camera)}
  }
  function size(){
    if(active<0||!renderer)return;
    const stage=cards[active].querySelector('.sip-stage');
    const rect=stage.getBoundingClientRect();
    if(rect.width<1||rect.height<1)return;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2));
    renderer.setSize(rect.width,rect.height,false);
    const originalHeight = rect.height - 100;
    camera.aspect = rect.width / originalHeight;
    camera.setViewOffset(
      rect.width,
      originalHeight,
      0,
      0,
      rect.width,
      rect.height
    );
    // Keep the sculpture fully visible on narrow mobile screens, rather than cut the corners.
    const aspect=camera.aspect;
    const distance=aspect<.95?Math.max(11.4,5.7/(aspect*2*Math.tan(rad(camera.fov/2)))):9.6;
    camera.position.set(0,1.05,distance);
    camera.lookAt(0,.22,0);
    camera.updateProjectionMatrix();
    if(title)title.quaternion.copy(camera.quaternion);
    fitTitle();render();
  }
  function selectVisible(){
    const idx=cards.findIndex(c=>!c.hidden);
    if(idx===-1||idx===active)return;
    active=idx;turn=0;stop();
    const stage=cards[idx].querySelector('.sip-stage');
    stage.appendChild(renderer.domElement);stage.classList.remove('loaded');
    cards.forEach((c,j)=>{if(j!==idx)c.querySelector('.sip-stage').classList.remove('loaded')});
    rebuild(idx);
    if(resizeObs)resizeObs.disconnect();
    resizeObs=new ResizeObserver(size);resizeObs.observe(stage);
    size();setTheme();
  }
  function tick(t){
    if(!playing)return;
    if(last)turn+=(Math.min(t-last,100)/1000)*Math.PI*2/60;
    last=t;sculpture.rotation.y=turn;render();frameID=requestAnimationFrame(tick);
  }
  function stop(){
    playing=false;last=0;if(frameID)cancelAnimationFrame(frameID);
    play.setAttribute('aria-pressed','false');play.querySelector('.sip-motion-label').textContent='Play rotation';
  }
  function toggle(){
    if(playing){stop();return;}
    if(!renderer||active<0)return;cards[active].querySelector('.sip-stage').classList.add('loaded');playing=true;last=0;play.setAttribute('aria-pressed','true');play.querySelector('.sip-motion-label').textContent='Pause rotation';frameID=requestAnimationFrame(tick);
  }
  function updateTheme(){
    const value=document.body.classList.contains('quarto-dark')?'dark':'light';
    if(root.dataset.mode!==value){root.dataset.mode=value;setTheme();}
  }
  new MutationObserver(updateTheme).observe(document.body,{attributes:true,attributeFilter:['class']});
  updateTheme();
  play.disabled=true;
  play.addEventListener('click',toggle);
  function init(){
    try{
      renderer=new THREE.WebGLRenderer({alpha:true,antialias:true,premultipliedAlpha:true});
      renderer.setClearColor(0,0);
      renderer.outputColorSpace=THREE.SRGBColorSpace;
      renderer.toneMapping=THREE.NeutralToneMapping||THREE.ACESFilmicToneMapping;
      renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;
      renderer.domElement.setAttribute('role','img');
      renderer.domElement.setAttribute('aria-label','Three-dimensional metallic frames superimposed on the word Perspective with a studio shadow.');
      renderer.domElement.addEventListener('webglcontextlost',e=>{e.preventDefault();stop();cards[active]?.querySelector('.sip-stage')?.classList.remove('loaded');play.disabled=true;status.textContent='The static view is available.'});
      scene=new THREE.Scene();camera=new THREE.PerspectiveCamera(36,1,.1,60);camera.position.set(0,1.05,9.6);camera.lookAt(0,.22,0);
      const pmrem=new THREE.PMREMGenerator(renderer);const env=pmrem.fromEquirectangular(envTex);scene.environment=env.texture;pmrem.dispose();
      materials={
        metal:new THREE.MeshStandardMaterial({color:'#939ba4',metalness:.60,roughness:.49,envMapIntensity:.72}),
        mint:new THREE.MeshStandardMaterial({color:'#5EE6A8',metalness:.22,roughness:.32,envMapIntensity:.45})
      };
      // Satin finish: compress only the extremes of the metal's rendered luminance.
      // The underlying PBR geometry, lights, shadows and mint material remain unchanged.
      materials.metal.onBeforeCompile=shader=>{
        shader.uniforms.sipMetalLow=metalTone.low;
        shader.uniforms.sipMetalHigh=metalTone.high;
        shader.uniforms.sipMetalEnabled=metalTone.enabled;
        shader.fragmentShader=`uniform float sipMetalLow;
uniform float sipMetalHigh;
uniform float sipMetalEnabled;
float sipSoftMax(float a,float b,float k){
  float h=max(k-abs(a-b),0.0)/k;
  return max(a,b)+h*h*k*0.25;
}
`+shader.fragmentShader;
        shader.fragmentShader=shader.fragmentShader.replace('#include <tonemapping_fragment>',`#include <tonemapping_fragment>
  float sipLum=dot(gl_FragColor.rgb,vec3(0.2126,0.7152,0.0722));
  float sipSatin=sipSoftMax(sipLum,sipMetalLow,0.035);
  sipSatin=-sipSoftMax(-sipSatin,-sipMetalHigh,0.045);
  vec3 sipAdjusted=mix(vec3(sipSatin),gl_FragColor.rgb*(sipSatin/max(sipLum,0.0001)),smoothstep(0.0,0.025,sipLum));
  gl_FragColor.rgb=mix(gl_FragColor.rgb,sipAdjusted,sipMetalEnabled);
`);
      };
      materials.metal.customProgramCacheKey=()=> 'sip-satin-tonal-range-v2';
      // One directional studio key with an actual shadow map. Environment is a reflection enclosure, not an additional point light.
      light=new THREE.DirectionalLight('#fff9f3',3.15);
      light.position.set(-4.8,7.7,5.2);light.target.position.set(0,0,0);
      light.castShadow=true;light.shadow.mapSize.set(2048,2048);
      light.shadow.camera.left=-6;light.shadow.camera.right=6;light.shadow.camera.top=6;light.shadow.camera.bottom=-6;light.shadow.camera.near=.1;light.shadow.camera.far=25;light.shadow.normalBias=.022;light.shadow.bias=-.00015;light.shadow.radius=4;
      scene.add(light,light.target);
      ground=new THREE.Mesh(new THREE.PlaneGeometry(40,40),new THREE.ShadowMaterial({color:0,opacity:.4,depthWrite:false}));
      ground.rotation.x=-Math.PI/2;ground.position.y=-2.48;ground.receiveShadow=true;ground.renderOrder=1;scene.add(ground);
      selectVisible();cards[active].querySelector('.sip-stage').classList.add('loaded');play.disabled=false;
      if(reduced.matches){
        status.textContent='Motion is paused by default.';
      } else {
        toggle();
      }
    }catch(e){
      status.textContent='The static view is available.';
      play.disabled=true;console.error(e);
    }
  }
  if(typeof THREE==='undefined'){play.disabled=true;status.textContent='The static view is available.';return;}
  if(document.fonts)document.fonts.load('700 24px Manrope').then(init,init);else init();
})();
