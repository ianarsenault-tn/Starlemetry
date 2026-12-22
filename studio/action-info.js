// Presentation hints only. The live catalog and hold flags always come from the current game session.
const actionHints={
  v_invoke_ping:['Sensor ping','radar','Send a pulse to reveal nearby contacts. Choose a hold time to charge the ping.'],
  v_toggle_landing_system:['Landing gear','gear','Toggle the landing gear. Check its reported position after each command.'],
  v_deploy_landing_system:['Deploy gear','gear','Lower the landing gear. This action only deploys it.'],
  v_retract_landing_system:['Retract gear','gear','Raise the landing gear. This action only retracts it.'],
  v_lights:['Exterior lights','light','Toggle the vehicle’s external lights.'],
  v_toggle_docking_request:['Request docking','radio','Send or cancel a docking request for your current target.'],
  v_lock_all_doors:['Lock doors','lock','Lock the vehicle’s doors to restrict entry.'],
  v_close_all_doors:['Close doors','door','Close the vehicle’s doors. Check that the entrances are clear.'],
  v_flightready:['Flight ready','flight','Prepare the vehicle’s systems for flight.'],
  v_ifcs_speed_limiter_toggle:['Speed limiter','speed','Toggle the flight computer’s speed limit.'],
  v_power_set_on:['Power on','power','Switch vehicle power on.'],
  v_power_set_off:['Power off','power','Turn off vehicle power. Check that you are safely parked first.'],
  v_lights_on:['Lights on','light','Turn on exterior lighting.'],
  v_lights_off:['Lights off','light','Turn off exterior lighting.'],
  v_unlock_all_doors:['Unlock doors','lock','Unlock the vehicle’s doors. Anyone nearby may be able to enter.'],
  v_open_all_doors:['Open doors','door','Open the vehicle’s doors. Check exterior conditions first.'],
  v_ifcs_cruise_mode_toggle:['Cruise mode','speed','Toggle cruise mode on the flight computer.'],
  v_ifcs_toggle_vector_decoupling:['Coupled flight','flight','Switch between coupled and decoupled flight.'],
  v_target_hail:['Hail target','radio','Open a comms request with the selected target.'],
  v_toggle_qdrive_engagement:['Quantum drive','drive','Toggle quantum drive engagement. Check your route first.'],
  v_toggle_mining_laser_type:['Mining mode','mining','Switch the active mining laser mode.'],
  v_salvage_toggle_gimbal_mode:['Salvage gimbal','salvage','Switch aiming modes for the salvage head.'],
  v_scanning_trigger_scan:['Scan target','scan','Scan the object in your sights.'],
  v_eject:['Eject','eject','Leave the vehicle by ejecting. This can cost you your ship.'],
  v_self_destruct:['Self-destruct','eject','This action can destroy the ship and endanger its crew.'],
  v_jettison_volatile_cargo:['Jettison cargo','eject','Release volatile cargo. Check your surroundings first.']
};
const layoutActions=[
  ['v_invoke_ping','Sensors',true],['v_toggle_landing_system','Flight'],['v_lights','Vehicle'],
  ['v_toggle_docking_request','Comms'],['v_lock_all_doors','Vehicle'],['v_close_all_doors','Vehicle'],
  ['v_flightready','Flight'],['v_ifcs_speed_limiter_toggle','Flight'],['v_power_set_on','Vehicle'],
  ['v_target_hail','Comms'],['v_toggle_mining_laser_type','Industry'],['v_salvage_toggle_gimbal_mode','Industry'],
  ['v_deploy_landing_system','Flight'],['v_retract_landing_system','Flight'],
  ['v_scanning_trigger_scan','Sensors'],['v_toggle_qdrive_engagement','Flight'],['v_eject','Flight',false,true]
].map(([name,category,holdable=false,guarded=false])=>({name,category,holdable,guarded}));

// All glyphs share a 24-unit grid, from the selection keys to the scope.
const actionPaths={
  radar:'M20 7a10 10 0 1 1-5-4.5M17 2l-5 10m5-3a6 6 0 1 1-8-2M11 12a1 1 0 1 0 2 0 1 1 0 1 0-2 0M7 17h.3M19 14h.3',
  gear:'M4 3h16M9 3v6l3 3 3-3V3M12 12v8M5 17a3 3 0 1 0 6 0 3 3 0 0 0-6 0M13 17a3 3 0 1 0 6 0 3 3 0 0 0-6 0',
  light:'M13 4q-4 8 0 16c12-1 12-15 0-16M9 5 2 8m6 2-6 3m6 2-6 3m7 1-4 2',
  lock:'M7 10V7a5 5 0 0 1 10 0v3M5 10h14v11H5zM12 14v3',
  door:'M3 21V6l3-3h12l3 3v15M12 4v16m-9 0h18M9 11v3m6-3v3',
  radio:'M9 18v-2a6 6 0 1 1 6 0v2M5 6a10 10 0 0 0 0 13M19 6a10 10 0 0 1 0 13M10 11a2 2 0 1 0 4 0 2 2 0 0 0-4 0m2 2v9',
  flight:'M12 2 2 19l10-4 10 4L12 2Zm-4 19 4-2 4 2M12 9v3',
  speed:'M3 18a10 10 0 1 1 18 0M6 18h12m-6-4 5-6M5 11l2 1m5-6v2m7 4-1 1',
  power:'M12 2v10M7 5a9 9 0 1 0 10 0',
  drive:'M12 2 3 15l9-4 9 4L12 2ZM5 18l7-3 7 3m-5 3-2-1-2 1',
  mining:'M2 17 8 9l7 3 5 9H5zM21 2l-9 9M18 2h4v4M7 2l1 4M2 6l3 2',
  salvage:'M5 3 2 9l6 8 4-2 4 2 6-8-3-6M8 6l4-3 4 3v5l-4 2-4-2zM9 19v3m6-3v3',
  scan:'M2 9V3h6m8 0h6v6M2 15v6h6m8 0h6v-6M3 12h18M7 9l5-3 5 3M7 15l5 3 5-3',
  eject:'M2 17h20v4H2zM3 14l9-11 9 11z',
  emote:'M9 5a3 3 0 1 0 6 0 3 3 0 1 0-6 0M3 7l9 5 9-5m-9 5v4l-5 6m5-6 5 6',
  generic:'M12 2 3 7v10l9 5 9-5V7zM3 7l9 5 9-5m-9 5v10'
};
function actionWords(value){
  return value.replace(/([a-z])([A-Z])/g,'$1 $2').replace(/[_./-]+/g,' ').trim()
    .replace(/^\w/,c=>c.toUpperCase()).replace(/\b(vtol|ifcs|eva|hud|scm|qt|atc|ui)\b/gi,c=>c.toUpperCase());
}
function describeAction(item){
  const id=item.name.toLowerCase(),group=actionWords(item.category||'Other')||'Other';
  const [title,kind,help]=Object.hasOwn(actionHints,id)?actionHints[id]:[];
  const icon=kind||Object.keys(actionPaths).find(word=>id.includes(word))||
    (/hail|comms/.test(id)?'radio':/ifcs|vtol/.test(id)?'flight':'generic');
  return {...item,group,icon,title:title||actionWords(item.name.replace(/^(v|vehicle|player)_/i,''))||item.name,
    help:help||'Available through the game’s '+group+' controls. Check the action ID and your current mode before sending.'};
}
