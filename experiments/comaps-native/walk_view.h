/* SPDX-License-Identifier: Apache-2.0
 * Manual endpoint selection and preview; no positioning or persisted history.
 */
static void route_cancel(bool clear){
 struct map_store_page*p=(void*)map_store_control;__atomic_store_n(&p->route_revision,++route_revision,__ATOMIC_RELEASE);route_step_pending=false;route_pick=0;
 route_display.status=WALK_IDLE;route_display.count=0;
 if(clear){route_have=0;route_open=false;memset(route_ends,0,sizeof(route_ends));memset(&route_display,0,sizeof(route_display));}
 changed=true;
}
static void route_poll(void){
 if(!route_step_pending||route_busy||address_loading||storage_state||private_busy)return;
 route_step_pending=false;route_busy=true;struct map_store_page*p=(void*)map_store_control;p->command=route_display.status==WALK_WORK?MAP_STORE_ROUTE_STEP:MAP_STORE_ROUTE;p->region=loaded_region;p->requested_us=us();
 memcpy(p->route_endpoints,route_ends,sizeof(route_ends));__atomic_store_n(&p->sequence,++storage_sequence,__ATOMIC_RELEASE);microkit_notify(2);
}
static void route_begin(void){
 if(route_have!=3||!viewer_routing)return;route_cancel(false);route_display.status=WALK_IDLE;route_step_pending=true;route_poll();changed=true;
}
static void route_endpoint(unsigned which,struct walk_point point){
 route_cancel(false);route_ends[which]=point;route_have|=1u<<which;route_open=true;selection_clear();changed=true;
}
static void route_choose(unsigned which){
 if(selected_feature&&selected_feature<=map.feature_count){struct map_feature*f=&map.features[selected_feature-1];struct map_point p=map.points[f->first+f->count/2];route_endpoint(which,(struct walk_point){p.x,p.y});}
 else{route_cancel(false);route_pick=which+1;route_open=true;changed=true;}
}
static bool route_button(unsigned value){
 if(value&&my>=(int)BOTTOM&&mx>=W-90){search_close();private_mode=0;region_picker=false;route_open=!route_open;route_pick=0;changed=true;return true;}
 if(!route_open)return false;
 if(value&&my>=(int)BOTTOM-136&&my<(int)BOTTOM){
  int y=my-(BOTTOM-136);if(y<32&&mx>=W-50){route_cancel(true);return true;}
  if(y>=50&&y<82){route_choose(mx<W/2?0:1);return true;}
  if(y>=88&&y<122){if(mx<W/2)route_begin();else route_cancel(true);return true;}
  return true;
 }
 return my>=(int)BOTTOM-136&&my<(int)BOTTOM;
}
static void route_draw_path(void){
 if(route_display.status==WALK_READY)for(unsigned i=1;i<route_display.count;i++){struct walk_point a=route_display.points[i-1],b=route_display.points[i];line(sx(a.x),sy(a.y),sx(b.x),sy(b.y),7,0xffffff);line(sx(a.x),sy(a.y),sx(b.x),sy(b.y),4,0x008eaf);}
 for(unsigned i=0;i<2;i++)if(route_have&(1u<<i)){int x=sx(route_ends[i].x),y=sy(route_ends[i].y);if(x>=10&&x<W-10&&y>=TOP+10&&y<(int)BOTTOM-10){fill(x-7,y-7,15,15,i?0xe75a63:0x169c70);text(x-5,y+5,13,0xffffff,i?"B":"A");}}
}
static void route_draw_panel(void){
 int top=BOTTOM-136;fill(6,top,W-12,130,0x102c3a);fill(6,top,W-12,2,0x34cddd);text(16,top+24,19,0xe9f7fb,"Walking route");text(W-39,top+24,24,0x92e3e0,"×");
 char label[104];const char*status=route_pick==1?"Tap the map to choose start":route_pick==2?"Tap the map to choose destination":route_busy||route_step_pending?"Calculating offline…":route_display.status==WALK_NO_PATH?"No connected walking route":route_display.status==WALK_TOO_FAR?"Outside walk area / more than 100 m from paths":route_display.status==WALK_CAPACITY?"Route exceeds preview capacity":route_display.status==WALK_BAD_GRAPH?"Walking data unavailable or damaged":"Vaduz / Schaan · choose endpoints";
 if(route_display.status==WALK_READY){snprintf(label,sizeof(label),"%.0f m · ~%.0f min at 5 km/h · snaps %.0f/%.0f m",route_display.cm/100.,ceil(route_display.cm/8333.333),route_display.snap_start_cm/100.,route_display.snap_end_cm/100.);status=label;}
 clipped_text(16,top+43,12,0x91b5c5,status,W-30,false);
 for(unsigned i=0;i<2;i++){int x=12+i*(W/2-2);fill(x,top+50,W/2-20,32,route_pick==i+1?0x286376:0x183c4a);text(x+8,top+72,14,0x92e3e0,selected_feature?(i?"End here":"Start here"):(route_have&(1u<<i))?(i?"Change end":"Change start"):(i?"Pick end":"Pick start"));}
 fill(12,top+88,W/2-20,34,0x245566);text(22,top+111,15,0x92e3e0,"Plan walk");fill(W/2+10,top+88,W/2-22,34,0x183c4a);text(W/2+20,top+111,15,0x92e3e0,route_busy?"Cancel":"Clear");
}
static void route_reply(void){
 struct map_store_page*p=(void*)map_store_control;route_busy=false;
 if(p->result){route_display.status=WALK_BAD_GRAPH;route_display.count=0;route_step_pending=false;}
 else if(p->route_reply==route_revision){
  const struct walk_result*r=(void*)map_store_bytes;
  if(p->length!=sizeof(*r)||r->revision!=route_revision||r->count>WALK_PATH||r->status>WALK_BAD_GRAPH){route_display.status=WALK_BAD_GRAPH;route_display.count=0;}
  else {memcpy(&route_display,r,sizeof(route_display));route_elapsed=p->route_us;route_step_pending=r->status==WALK_WORK;
   if(r->status==WALK_READY&&r->count){double lo=r->points[0].x,hi=lo,bottom=r->points[0].y,top=bottom;for(unsigned i=1;i<r->count;i++){lo=fmin(lo,r->points[i].x);hi=fmax(hi,r->points[i].x);bottom=fmin(bottom,r->points[i].y);top=fmax(top,r->points[i].y);}units=fmax(0.000001,fmax((hi-lo)/(W-48),(top-bottom)/fmax(40.,BOTTOM-TOP-164.))*1.15);cx=(lo+hi)/2;cy=(bottom+top)/2-68*units;constrain();zoom_level=0;double u=initial_units;while(zoom_level<6&&u>units){u/=1.5;zoom_level++;}last_layout.count=0;}
  }
 }
 if(address_pending_command){unsigned c=address_pending_command,r=address_pending_region;address_pending_command=0;storage_request(c,r);}
 else {route_poll();address_poll();if(!route_busy&&!route_step_pending)spatial_maybe();}
 if(!route_busy||us()-route_draw_at>100000){route_draw_at=us();changed=true;draw();}
}
