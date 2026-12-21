// The hull is an exterior survey, rendered as oriented discs. A separate
// depth pass picks out the ridges of the visible surface without exposing
// every edge of every plate on the opposite side.
import * as THREE from 'three';

function decode(data){
  const view=new DataView(data.buffer,data.byteOffset,data.byteLength);
  const length=view.getUint32(12,true),start=length+28;
  if(view.getUint32(0,true)!==0x46546c67||view.getUint32(8,true)!==data.length||start>=data.length)
    throw Error('Incomplete ship survey');
  const doc=JSON.parse(new TextDecoder().decode(data.subarray(20,length+20)));
  const n=doc.accessors[0].count,pitch=doc.meshes[0].extras.pitch;
  if(start+n*12!==data.length||!Number.isFinite(pitch)||pitch<=0)throw Error('Invalid ship survey');
  const packed=new Int16Array(data.buffer,data.byteOffset+start,n*6);
  const positions=new Float32Array(3*n),intensity=new Uint8Array(n);
  const normals=new Int8Array(3*n);
  for(let i=0;i<n;i++){
    for(let j=0;j<3;j++){
      positions[3*i+j]=packed[6*i+j]/32767;
      normals[3*i+j]=data[start+12*i+8+j];
    }
    intensity[i]=data[start+12*i+11];
  }
  const geom=new THREE.BufferGeometry();
  geom.setAttribute('position',new THREE.BufferAttribute(positions,3));
  geom.setAttribute('normal',new THREE.BufferAttribute(normals,3,true));
  geom.setAttribute('reading',new THREE.BufferAttribute(intensity,1,true));
  geom.userData.pitch=pitch;
  return geom;
}

function surface(){
  return new THREE.ShaderMaterial({
    uniforms:{footprint:{value:1},pixelDepth:{value:1}},
    vertexShader:`
      attribute float reading;
      uniform float footprint;
      varying vec3 facing;
      varying float sky,diameter;
      void main(){
        vec4 eye=modelViewMatrix*vec4(position,1.);
        gl_Position=projectionMatrix*eye;
        facing=normalize(normalMatrix*normal);
        sky=reading;
        diameter=max(2.1,2.12*footprint+.65);
        gl_PointSize=diameter;
      }`,
    fragmentShader:`
      varying vec3 facing;
      varying float sky,diameter;
      uniform float pixelDepth;
      void main(){
        vec2 p=(gl_PointCoord-.5)*vec2(2.,-2.);
        vec3 n=facing.z<0.?-facing:facing;
        float dz=dot(n.xy,p)/max(.38,n.z);
        if(dot(p,p)+dz*dz*.72>1.)discard;
        gl_FragDepth=gl_FragCoord.z+pixelDepth*diameter*.5*dz;
        gl_FragColor=vec4(n*.5+.5,max(.04,sky));
      }`
  });
}

function develop(target){
  return new THREE.ShaderMaterial({
    depthTest:false,depthWrite:false,
    uniforms:{sheet:{value:target.texture},rangeMap:{value:target.depthTexture},
      texel:{value:new THREE.Vector2()},unit:{value:1},dial:{value:0}},
    vertexShader:`
      varying vec2 uv0;
      void main(){uv0=uv;gl_Position=vec4(position.xy,0.,1.);}`,
    fragmentShader:`
      varying vec2 uv0;
      uniform sampler2D sheet,rangeMap;
      uniform vec2 texel;
      uniform float unit,dial;
      void main(){
        vec4 data=texture2D(sheet,uv0);
        if(data.a<.01)discard;
        vec3 n=normalize(data.rgb*2.-1.);
        float z=texture2D(rangeMap,uv0).x;
        float ridge=0.,shade=0.,cavity=0.;
        for(int i=0;i<8;i++){
          float a=float(i)*.78539816;
          vec2 v=vec2(cos(a),sin(a));
          vec2 dir=texel*v;
          vec4 near=texture2D(sheet,uv0+dir*1.6);
          float gap=(texture2D(rangeMap,uv0+dir*1.6).x-z)*unit;
          float slope=dot(v,n.xy)/max(.27,n.z);
          float fold=gap-1.6*slope;
          ridge+=smoothstep(.4,3.5,fold)*.9+.5*smoothstep(.05,.53,length(data.rgb-near.rgb));
          cavity+=smoothstep(.4,4.,-fold);
          float d=(z-texture2D(rangeMap,uv0+dir*6.).x)*unit-1.;
          shade+=smoothstep(0.,9.,d+6.*slope)*(1.-smoothstep(25.,75.,d));
        }
        ridge*=.125;shade*=.125;cavity*=.125;
        vec3 sun=normalize(vec3(-.67,.8,.43));
        vec3 bounce=normalize(vec3(.82,-.12,.36));
        float mainLight=max(0.,dot(sun,n));
        float rim=pow(max(0.,dot(bounce,n)),3.);
        float edge=pow(1.-abs(n.z),2.45);
        float glint=pow(max(0.,dot(normalize(sun+vec3(0.,0.,1.)),n)),21.);
        float ao=mix(.18,1.,smoothstep(.0,.96,data.a));
        float t=(.10+.70*mainLight+.19*rim+.3*glint+.013*dial)*ao;
        t*=1.-.72*shade-.50*cavity;
        vec3 ink=vec3(.02,.09,.19);
        vec3 color=mix(ink,vec3(.065,.54,.82),smoothstep(.11,.79,t));
        color=mix(color,vec3(.81,.95,1.),smoothstep(.55,1.04,t));
        color+=vec3(.04,.24,.38)*rim*ao;
        color+=vec3(.24,.46,.57)*edge*(.45+.55*ao);
        color+=vec3(.46,.88,1.)*min(.72,ridge)*mix(1.,.57,dial);
        color*=1.-.077*(1.-dial)*(.5+.5*cos(gl_FragCoord.y*1.44));
        gl_FragColor=vec4(color,1.);
      }`
  });
}

export function hangarRenderer(){
  const renderer=new THREE.WebGLRenderer({alpha:true,powerPreference:'low-power'});
  renderer.setClearColor(0x000000,0);
  const scan=new THREE.Scene(),camera=new THREE.OrthographicCamera(-1,1,1,-1,1,7);
  const target=new THREE.WebGLRenderTarget(8,8,{minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter,
    depthTexture:new THREE.DepthTexture(8,8,THREE.UnsignedIntType)});
  const form=new THREE.Points(new THREE.BufferGeometry(),surface());
  form.frustumCulled=false;scan.add(form);
  const pass=new THREE.Scene(),plate=new THREE.Mesh(new THREE.PlaneGeometry(2,2),develop(target));
  plate.frustumCulled=false;pass.add(plate);

  let active=null;
  function render(bytes,canvas,azimuth=0,elevation=Math.PI/2,zoom=1,dial=false){
    if(bytes!==active){
      const geometry=decode(bytes);
      form.geometry.dispose();form.geometry=geometry;active=bytes;
    }
    const px=dial?1:Math.min(2,Math.max(1.6,window.devicePixelRatio||1));
    const w=dial?544:Math.max(1,Math.round(canvas.clientWidth*px)),h=dial?544:Math.max(1,Math.round(canvas.clientHeight*px));
    const a=w/h,dx=Math.sin(azimuth),dz=Math.cos(azimuth),dy=Math.sin(elevation),r=Math.cos(elevation);
    camera.position.set(dx*r*4,dy*4,dz*r*4);
    camera.up.set(-dx*dy,r,-dz*dy);camera.lookAt(0,0,0);
    const pos=form.geometry.attributes.position.array;
    let left=Infinity,right=-Infinity,low=Infinity,high=-Infinity,radius=0;
    for(let i=0;i<pos.length;i+=3){
      const x=pos[i]*dz-pos[i+2]*dx,y=pos[i+1]*r-(pos[i]*dx+pos[i+2]*dz)*dy;
      left=Math.min(left,x);right=Math.max(right,x);low=Math.min(low,y);high=Math.max(high,y);
      radius=Math.max(radius,x*x+y*y);
    }
    const half=dial?Math.sqrt(radius)*1.045:Math.max((right-left)/a,high-low)*.565/zoom;
    const cx=dial?0:(left+right)*.5,cy=dial?0:(low+high)*.5;
    Object.assign(camera,{left:cx-a*half,right:cx+a*half,top:cy+half,bottom:cy-half});
    camera.updateProjectionMatrix();
    if(target.width!==w||target.height!==h){
      renderer.setSize(w,h,false);target.setSize(w,h);
    }
    const unit=h/(2*half);
    form.material.uniforms.footprint.value=form.geometry.userData.pitch*unit;
    form.material.uniforms.pixelDepth.value=1/(6*unit);
    const uniforms=plate.material.uniforms;
    uniforms.texel.value.set(1/w,1/h);
    uniforms.unit.value=unit*6;
    uniforms.dial.value=Number(dial);
    renderer.setRenderTarget(target);renderer.render(scan,camera);
    renderer.setRenderTarget(null);renderer.render(pass,camera);
    if(renderer.getContext().isContextLost())throw Error('Ship graphics unavailable');
    if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
    const ctx=canvas.getContext('2d');
    ctx.clearRect(0,0,w,h);ctx.drawImage(renderer.domElement,0,0);
  }
  return {render};
}
