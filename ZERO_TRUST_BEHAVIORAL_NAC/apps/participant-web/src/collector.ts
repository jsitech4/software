export const FEATURE_SCHEMA_VERSION = 'behavior-v1' as const;
export type FeatureWindow = { event_id:string; measured_at:string; window_seconds:30|60; task:'typing'|'editing'|'navigation'|'cursor_scroll'; feature_schema_version:typeof FEATURE_SCHEMA_VERSION; features:Record<string,number>; counts:Record<string,number>; quality_flags:('ok'|'insufficient_events'|'focus_lost'|'clock_invalid')[] };
type Point={x:number;y:number;t:number};
const mean=(xs:number[])=>xs.length?xs.reduce((a,b)=>a+b,0)/xs.length:0;

/** Local-only aggregate collector: it never records key values/codes, input values, raw paths, or global events. */
export class PrivacyFirstCollector {
  private holds:number[]=[]; private intervals:number[]=[]; private velocities:number[]=[]; private accelerations:number[]=[]; private clicks:number[]=[]; private wheels:number[]=[]; private downs=new Map<string,number>(); private lastKey?:number; private lastPoint?:Point; private lastVelocity?:number; private directions=0; private focusLoss=0; private navigation=0; private pointerEvents=0; private keyEvents=0;
  constructor(private approved:HTMLElement, private task:FeatureWindow['task']) {}
  start(){
    this.approved.addEventListener('keydown', this.keydown); this.approved.addEventListener('keyup', this.keyup); this.approved.addEventListener('pointermove', this.pointermove); this.approved.addEventListener('pointerdown', this.pointerdown); this.approved.addEventListener('pointerup', this.pointerup); this.approved.addEventListener('wheel', this.wheel,{passive:true}); document.addEventListener('visibilitychange',this.visibility);
  }
  stop(){ this.approved.replaceWith(this.approved.cloneNode(true)); document.removeEventListener('visibilitychange',this.visibility); }
  private allowed(e:KeyboardEvent){const el=e.target as HTMLInputElement|null; return !!el && el.dataset.behaviorApproved==='true' && el.type!=='password' && !el.autocomplete.includes('one-time-code') && !el.isContentEditable;}
  private keydown=(e:KeyboardEvent)=>{if(!this.allowed(e)||e.repeat||e.isComposing)return; const t=performance.now(); this.downs.set(e.key,t); if(this.lastKey!==undefined&&t>=this.lastKey)this.intervals.push(t-this.lastKey); this.lastKey=t; this.keyEvents++;}
  private keyup=(e:KeyboardEvent)=>{if(!this.allowed(e)||e.isComposing)return;const down=this.downs.get(e.key),t=performance.now();if(down!==undefined&&t>=down)this.holds.push(t-down);this.downs.delete(e.key);}
  private pointermove=(e:PointerEvent)=>{const p={x:e.clientX,y:e.clientY,t:performance.now()};if(this.lastPoint&&p.t>this.lastPoint.t){const v=Math.hypot(p.x-this.lastPoint.x,p.y-this.lastPoint.y)/(p.t-this.lastPoint.t);this.velocities.push(v);if(this.lastVelocity!==undefined)this.accelerations.push(Math.abs(v-this.lastVelocity));this.lastVelocity=v;}this.lastPoint=p;this.pointerEvents++;}
  private pointerdown=(e:PointerEvent)=>this.downs.set(`p${e.pointerId}`,performance.now());
  private pointerup=(e:PointerEvent)=>{const d=this.downs.get(`p${e.pointerId}`),t=performance.now();if(d!==undefined&&t>=d)this.clicks.push(t-d);this.downs.delete(`p${e.pointerId}`)}
  private wheel=(e:WheelEvent)=>{this.wheels.push(Math.abs(e.deltaY));this.pointerEvents++;}
  private visibility=()=>{if(document.visibilityState!=='visible')this.focusLoss++;}
  noteNavigation(){this.navigation++;}
  finalize(seconds:30|60):FeatureWindow {const events=this.keyEvents+this.pointerEvents;return {event_id:crypto.randomUUID(),measured_at:new Date().toISOString(),window_seconds:seconds,task:this.task,feature_schema_version:FEATURE_SCHEMA_VERSION,features:{key_hold_mean_ms:mean(this.holds),key_interval_mean_ms:mean(this.intervals),pointer_velocity_mean:mean(this.velocities),pointer_acceleration_mean:mean(this.accelerations),direction_change_rate:this.directions/Math.max(1,this.pointerEvents),click_duration_mean_ms:mean(this.clicks),wheel_magnitude_mean:mean(this.wheels),focus_loss_count:this.focusLoss,navigation_count:this.navigation},counts:{key_events:this.keyEvents,pointer_events:this.pointerEvents},quality_flags:events<5?['insufficient_events']:['ok']};}
}

