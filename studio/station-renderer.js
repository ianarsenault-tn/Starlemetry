// The shipyard shares the atlas canvas. Render a metal/roughness pass and one
// additive point pass after the planet, retaining the limb and procedural sky.
import * as THREE from 'three';
import {hangarRenderer} from './fleet-renderer.js';

function orbitLight(){
  const w=256,h=128,pixels=new Float32Array(w*h*4);
  for(let j=0;j<h;j++)for(let i=0;i<w;i++){
    const longitude=2*Math.PI*i/w,latitude=(j/h-.5)*Math.PI;
    const reflected=Math.exp(-Math.pow((latitude+.55)*2.83,2))*(.48+.33*Math.cos(longitude-1.6));
    const light=Math.exp(-Math.pow((latitude-.38)*5,2)-Math.pow((longitude-4.1)*2.2,2));
    const horizon=Math.exp(-Math.pow((latitude+.23)*19,2))*.35;
    pixels.set([.018+.27*reflected+2.6*light+horizon,.023+.48*reflected+2.52*light+horizon,
      .035+.93*reflected+2.34*light+horizon,1],(j*w+i)*4);
  }
  const texture=new THREE.DataTexture(pixels,w,h,THREE.RGBAFormat,THREE.FloatType);
  texture.mapping=THREE.EquirectangularReflectionMapping;
  texture.needsUpdate=true;
  return texture;
}
function metal(beaconTime){
  const material=new THREE.MeshStandardMaterial({vertexColors:true,metalness:.49,roughness:.5});
  material.onBeforeCompile=sh=>{
    sh.uniforms.beaconTime=beaconTime;
    sh.vertexShader='attribute float portLight; varying float power; varying vec3 localPos,localN;\n'+sh.vertexShader
      .replace('#include <begin_vertex>','#include <begin_vertex>\nlocalPos=position;localN=normal;power=portLight;');
    sh.fragmentShader=`
      varying float power;
      uniform float beaconTime;
      varying vec3 localPos,localN;
      float varPanel(vec2 v){
        vec3 p=fract(v.xyx*vec3(.1031,.1030,.0973));
        p+=dot(p,p.yzx+33.33);
        return fract((p.x+p.y)*p.z);
      }
      float lineAt(float x,float w){
        float d=abs(fract(x+.5)-.5);
        float aa=clamp(fwidth(x),.0001,1.);
        return (1.-smoothstep(w-aa*.5,w+aa*.5,d))*min(1.,w*2./aa);
      }
      float strata(vec3 p){
        vec3 cell=floor(p), f=fract(p);
        f=f*f*(3.-2.*f);
        vec2 a=cell.xy+cell.z*vec2(31.,57.);
        vec2 b=a+vec2(31.,57.);
        vec2 i=vec2(1.,0.), j=i.yx;
        float lo=mix(mix(varPanel(a),varPanel(a+i),f.x),mix(varPanel(a+j),varPanel(a+1.),f.x),f.y);
        float hi=mix(mix(varPanel(b),varPanel(b+i),f.x),mix(varPanel(b+j),varPanel(b+1.),f.x),f.y);
        return mix(lo,hi,f.z);
      }
    `+sh.fragmentShader;
    sh.fragmentShader=sh.fragmentShader.replace('#include <color_fragment>',`
      #include <color_fragment>
      vec3 nrm=abs(normalize(localN));
      vec2 uv=nrm.y>max(nrm.x,nrm.z)?localPos.xz:nrm.x>nrm.z?localPos.zy:localPos.xy;
      float r=length(localPos.xz);
      if(nrm.y>.76&&r>.16){
        uv=vec2(atan(localPos.x,localPos.z)/6.2831853*5.76,r);
      }
      vec2 major=uv*vec2(20.,32.);
      float seed=varPanel(floor(major));
      vec2 sub=major*vec2(4.,3.);
      float fleck=varPanel(floor(sub)+.73);
      float grain=varPanel(floor(uv*682.));
      float gap=max(lineAt(major.x,.018),lineAt(major.y,.022));
      float groove=max(lineAt(sub.x,.025),lineAt(sub.y,.019));
      float edge=lineAt(major.y-.039,.016)*.32+lineAt(major.x-.035,.012)*.3;
      float panel=.84+.24*seed+.13*fleck+.09*grain-.58*gap-.25*groove+edge;
      float grid=step(.88,seed)*step(.75,fract(major.y))*step(.16,fract(major.x))*step(fract(major.x),.84);
      float cuts=grid*(.5+.28*smoothstep(.41,.45,fract(sub.x*2.)));
      float paint=step(.11,abs(diffuseColor.r-diffuseColor.b));
      float age=smoothstep(.6,.93,grain+.25*fleck);
      vec3 metalColor=diffuseColor.rgb;
      if(power< -1.5){
        vec3 rock=localPos*vec3(12.,19.,15.);
        rock.y+=rock.x*.56+rock.z*.37;
        float vein=strata(rock);
        float fracture=strata(rock*2.7+vein*1.54);
        float grit=strata(rock*8.1+fracture*1.93);
        float chips=strata(rock*17.1+grit*.99);
        float value=(.36+.73*vein+.4*fracture+.13*grit)*(.47+.69*chips+.38*grain);
        diffuseColor.rgb*=value*mix(vec3(.71,.82,1.08),vec3(1.05,1.,.99),vein);
      }else if(power<-.5){
        float vein=varPanel(floor(uv*79.));
        diffuseColor.rgb*=.51+.36*grain+.29*vein+.28*fleck;
      }else{
        float soot=strata(localPos*19.)*.18;
        diffuseColor.rgb*=clamp(panel-cuts-soot+.06,.16,1.4);
        diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.136,.14,.15),paint*age*.27);
      }
    `).replace('#include <roughnessmap_fragment>',`
      #include <roughnessmap_fragment>
      roughnessFactor=power<-.5?.92:clamp(.25+.24*seed+.07*grain+.17*paint+.14*gap,.18,.91);
    `).replace('#include <metalnessmap_fragment>',`
      #include <metalnessmap_fragment>
      metalnessFactor=power<-.5?.035:clamp(.61-.35*paint+.1*fleck-.12*seed,.06,.89);
    `).replace('#include <normal_fragment_maps>',`
      #include <normal_fragment_maps>
      if(power< -1.5){
        vec3 flatRock=normalize(cross(dFdx(-vViewPosition),dFdy(-vViewPosition)));
        vec3 patina=vec3(varPanel(floor(uv*253.)),grain,fleck)-.5;
        normal=normalize(mix(normal,flatRock,.79)+.33*patina);
      }
    `).replace('#include <emissivemap_fragment>',`
      #include <emissivemap_fragment>
      totalEmissiveRadiance += metalColor*max(power,0.)*2.7;
      if(abs(power-1.19)<.001)totalEmissiveRadiance=vec3(1.45,.016,.005);
      if(power>1.8&&beaconTime>0.)totalEmissiveRadiance*=.13+1.65*pow(.5+.5*cos(beaconTime*3.5),9.);
      vec2 pane=fract(major*vec2(7.,3.));
      float cabin=step(.22,pane.x)*step(pane.x,.76)*step(.61,pane.y)*step(pane.y,.81);
      float fade=1.-smoothstep(.28,1.2,fwidth(major.x)*7.);
      vec3 lightTint=mix(vec3(.84,.46,.18),vec3(.29,.59,.84),step(.51,fleck));
      totalEmissiveRadiance+=lightTint*cabin*fade*step(.81,seed)*step(.15,1.-nrm.y)*step(0.,power);
    `);
  };
  return material;
}
function createShipyard(canvas,gl){
  const renderer=new THREE.WebGLRenderer({canvas,context:gl,antialias:true,alpha:false});
  renderer.autoClear=false;
  renderer.toneMapping=THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure=1.17;
  renderer.shadowMap.enabled=true;
  renderer.shadowMap.type=THREE.PCFSoftShadowMap;
  const scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(36,1,.05,10);
  const star=new THREE.DirectionalLight(0xfff4e6,4.15);
  star.castShadow=true;
  star.shadow.mapSize.set(2048,2048);
  star.shadow.bias=-.00019;
  star.shadow.normalBias=.00145;
  Object.assign(star.shadow.camera,{near:.1,far:9,left:-1.04,right:1.04,bottom:-1.04,top:1.04});
  star.shadow.camera.updateProjectionMatrix();
  const fill=new THREE.DirectionalLight(0x99cfff,1.26);
  fill.position.set(.5,-.46,-.97);
  scene.add(star,fill,new THREE.HemisphereLight(0xafc2dd,0x88a9de,.24));
  scene.environment=orbitLight();scene.environmentIntensity=.89;
  const beaconTime={value:0};
  const hull=metal(beaconTime);
  const glow=new THREE.ShaderMaterial({
    uniforms:{height:{value:0},beaconTime},
    vertexShader:`
      attribute vec3 lightColor;
      varying vec3 tint;
      uniform float height;
      uniform float beaconTime;
      attribute float beacon;
      void main(){
        tint=lightColor;
        if(beacon>.5&&beaconTime>0.)tint*=.08+1.8*pow(.5+.5*cos(beaconTime*3.5),9.);
        vec4 p=modelViewMatrix*vec4(position,1.);
        gl_Position=projectionMatrix*p;
        gl_Position.z-=.001;
        gl_PointSize=clamp(height/(-p.z)*.045,6.,42.);
      }`,
    fragmentShader:`
      varying vec3 tint;
      void main(){
        vec2 d=gl_PointCoord-.5;
        float s=dot(d,d);
        float a=exp(-s*15.)*.13+exp(-s*73.)*.32+exp(-s*380.)*.83;
        gl_FragColor=vec4(tint,a);
      }`,
    transparent:true,blending:THREE.AdditiveBlending,depthTest:true,depthWrite:false,toneMapped:false
  });
  function read(doc,bin){
    function values(i){
      const a=doc.accessors[i],v=doc.bufferViews[a.bufferView];
      const T={5126:Float32Array,5121:Uint8Array,5123:Uint16Array,5125:Uint32Array}[a.componentType];
      const view=new T(bin.buffer,bin.byteOffset+v.byteOffset,v.byteLength/T.BYTES_PER_ELEMENT);
      return new THREE.BufferAttribute(view,view.length/a.count,!!a.normalized);
    }
    const prim=doc.meshes[0].primitives[0],atts=prim.attributes;
    const geometry=new THREE.BufferGeometry();
    const pos=values(atts.POSITION),light=values(atts._LIGHT),color=values(atts.COLOR_0);
    geometry.setAttribute('position',pos);
    geometry.setAttribute('normal',values(atts.NORMAL));
    geometry.setAttribute('color',color);geometry.setAttribute('portLight',light);
    geometry.setIndex(values(prim.indices));
    const mesh=new THREE.Mesh(geometry,hull);
    mesh.castShadow=true;mesh.receiveShadow=true;
    const points=[],colors=[],beacons=[];
    for(let i=0;i<pos.count;i++){
      if(light.getX(i)<1.23)continue;
      // Emissive boxes are baked with 24 face vertices per module.
      points.push(pos.getX(i),pos.getY(i),pos.getZ(i));
      beacons.push(light.getX(i)>1.8?1:0);
      colors.push(Math.sqrt(color.getX(i)),Math.sqrt(color.getY(i)),Math.sqrt(color.getZ(i)));
      i+=23;
    }
    const lamps=new THREE.BufferGeometry();
    lamps.setAttribute('position',new THREE.Float32BufferAttribute(points,3));
    lamps.setAttribute('lightColor',new THREE.Float32BufferAttribute(colors,3));
    lamps.setAttribute('beacon',new THREE.Float32BufferAttribute(beacons,1));
    mesh.add(new THREE.Points(lamps,glow));
    return {mesh,dispose(){scene.remove(mesh);if(displayed===mesh)displayed=null;geometry.dispose();lamps.dispose();}};
  }
  let displayed=null;
  function draw(model,state){
    renderer.resetState();
    const {cx,cy,angle,tilt,pitch,radius,light,zoom}=state;
    const dist=1.62+2.54/Math.max(.6,zoom);
    camera.position.set(0,0,dist);
    camera.fov=360/Math.PI*Math.atan(.5/(radius*Math.sqrt(dist*dist-1)));
    camera.aspect=canvas.width/canvas.height;
    camera.updateProjectionMatrix();
    const e=camera.projectionMatrix.elements;
    e[8]=1-2*cx;e[9]=2*cy-1;
    camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
    star.position.set(-.91*Math.cos(light),.43,.91*Math.sin(light)).multiplyScalar(4);
    glow.uniforms.height.value=canvas.height*zoom;
    beaconTime.value=state.time||0;
    star.castShadow=state.detail!==0;
    model.mesh.rotation.set(pitch,angle,tilt,'ZXY');
    // The dashboard and map share this renderer, but keep separate model lifetimes.
    if(displayed!==model.mesh){
      if(displayed)scene.remove(displayed);
      scene.add(displayed=model.mesh);
    }
    renderer.setViewport(0,0,canvas.width,canvas.height);
    renderer.clearDepth();
    renderer.render(scene,camera);
    renderer.resetState();
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.BROWSER_DEFAULT_WEBGL);
  }
  return {read,draw};
}
window.createShipyard=createShipyard;
window.createHangar=hangarRenderer;
