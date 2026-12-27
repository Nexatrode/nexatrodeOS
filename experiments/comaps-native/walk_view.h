/* SPDX-License-Identifier: Apache-2.0
 * Offline manual planning. Saved walks persist endpoints only, never directions.
 */
#define ROUTE_PANEL 174
static void route_cancel(bool clear){
 struct map_store_page*p=(void*)map_store_control;__atomic_store_n(&p->route_revision,++route_revision,__ATOMIC_RELEASE);route_step_pending=false;route_pick=0;route_chooser=false;route_endpoint_target=0;route_map_changed=false;
 memset(&route_display,0,sizeof(route_display));route_step=UINT32_MAX;route_steps=false;route_offset=0;
 if(clear){route_have=0;route_open=false;memset(route_ends,0,sizeof(route_ends));memset(route_labels,0,sizeof(route_labels));}
 changed=true;
}
static void route_poll(void){
 if(!route_step_pending||route_busy||address_loading||storage_state||private_busy)return;
 route_step_pending=false;route_busy=true;struct map_store_page*p=(void*)map_store_control;p->command=route_display.status==WALK_WORK?MAP_STORE_ROUTE_STEP:MAP_STORE_ROUTE;p->region=loaded_region;p->requested_us=us();
 memcpy(p->route_endpoints,route_ends,sizeof(route_ends));__atomic_store_n(&p->sequence,++storage_sequence,__ATOMIC_RELEASE);microkit_notify(2);
}
static void route_fit(unsigned first,unsigned last){
 if(route_display.status!=WALK_READY||first>last||last>=route_display.count)return;
 const struct walk_point*p=route_display.points;double lo=p[first].x,hi=lo,bottom=p[first].y,top=bottom;
 for(unsigned i=first+1;i<=last;i++){lo=fmin(lo,p[i].x);hi=fmax(hi,p[i].x);bottom=fmin(bottom,p[i].y);top=fmax(top,p[i].y);}
 units=fmax(.000001,fmax((hi-lo)/(W-48),(top-bottom)/fmax(40.,BOTTOM-TOP-ROUTE_PANEL-28.))*1.15);cx=(lo+hi)/2;cy=(bottom+top)/2-ROUTE_PANEL*.5*units;constrain();zoom_level=0;double u=initial_units;while(zoom_level<6&&u>units){u/=1.5;zoom_level++;}last_layout.count=0;changed=true;
}
static void route_begin(void){
 if(route_have!=3||!viewer_routing)return;selection_clear();route_cancel(false);route_step_pending=true;route_poll();changed=true;
}
static void route_endpoint(unsigned which,struct walk_point point){
 route_cancel(false);route_ends[which]=point;route_have|=1u<<which;route_open=true;
 snprintf(route_labels[which],WALK_NAME,"%s",selected_feature?selection_title:"Map point");selection_clear();changed=true;
}
static void route_endpoint_named(unsigned which,struct walk_point point,const char*name){
 route_endpoint(which,point);snprintf(route_labels[which],WALK_NAME,"%s",name);route_chooser=false;private_viewed=0;changed=true;
}
static void route_choose(unsigned which){
 if(selected_feature&&selected_feature<=map.feature_count){struct map_feature*f=&map.features[selected_feature-1];struct map_point p=map.points[f->first+f->count/2];route_endpoint(which,(struct walk_point){p.x,p.y});}
 else{route_cancel(false);route_endpoint_target=which+1;route_chooser=true;route_open=true;changed=true;}
}
static unsigned route_rows(void){int rows=((int)BOTTOM-TOP-108)/54;return rows<1?1:rows>6?6:rows;}
static void route_swap(void){
 if(route_have!=3)return;struct walk_point p=route_ends[0];route_ends[0]=route_ends[1];route_ends[1]=p;
 char name[WALK_NAME];memcpy(name,route_labels[0],WALK_NAME);memcpy(route_labels[0],route_labels[1],WALK_NAME);memcpy(route_labels[1],name,WALK_NAME);route_begin();
}
static bool route_button(unsigned value){
 if(value&&my>=(int)BOTTOM&&mx>=W-90){search_close();private_mode=0;region_picker=false;route_open=!route_open;route_steps=false;route_pick=0;changed=true;return true;}
 if(!route_open||search_open||private_mode||region_picker)return false;
 if(route_chooser){
  if(value&&my>=TOP&&my<(int)BOTTOM){unsigned target=route_endpoint_target;
   if(my<TOP+48&&mx>W-60){route_chooser=false;route_endpoint_target=0;}
   else if(my>=TOP+64&&my<TOP+108){search_begin();route_endpoint_target=target;route_chooser=false;}
   else if(my>=TOP+120&&my<TOP+164){private_begin();route_endpoint_target=target;route_chooser=false;}
   else if(my>=TOP+176&&my<TOP+220){route_chooser=false;route_pick=target;route_endpoint_target=0;}
   changed=true;
  }return true;
 }
 if(route_steps){
  if(value&&my>=TOP&&my<(int)BOTTOM){int y=my-(TOP+6);
   if(y<40&&mx>=W-52){route_steps=false;changed=true;}
   else if(y>=48&&y<48+(int)route_rows()*54){unsigned i=route_offset+(y-48)/54;if(i<route_display.steps){route_step=i;route_steps=false;selection_clear();route_fit(route_display.directions[i].first,route_display.directions[i].last);}}
   else if(my>=(int)BOTTOM-44){if(mx<W/3){route_offset=route_offset>route_rows()?route_offset-route_rows():0;}else if(mx>2*W/3){if(route_offset+route_rows()<route_display.steps)route_offset+=route_rows();}else{route_steps=false;route_step=UINT32_MAX;route_fit(0,route_display.count-1);}changed=true;}
  }return my>=TOP&&my<(int)BOTTOM;
 }
 if(value&&my>=(int)BOTTOM-ROUTE_PANEL&&my<(int)BOTTOM){
  int y=my-(BOTTOM-ROUTE_PANEL);if(y<32&&mx>=W-50){route_open=false;route_pick=0;changed=true;return true;}
  if(y<32&&mx>=W-180&&mx<W-110){private_walk_save();return true;}
  if(y<32&&mx>=W-110&&mx<W-50){private_walk_listing=true;private_begin();if(mp_opened())private_add_pending();return true;}
  if(y>=50&&y<82){route_choose(mx<W/2?0:1);return true;}
  if(y>=88&&y<122){if(mx<W/2)route_begin();else route_cancel(true);return true;}
  if(y>=128&&y<162){if(mx<W/3)route_swap();else if(mx<2*W/3){route_step=UINT32_MAX;route_fit(0,route_display.count-1);}else if(route_display.status==WALK_READY){route_steps=true;route_offset=0;changed=true;}return true;}
  return true;
 }
 return my>=(int)BOTTOM-ROUTE_PANEL&&my<(int)BOTTOM;
}
static void route_draw_path(void){
 if(viewer_routing_paged){double left=viewer_bounds[0]-viewer_origin[0],right=viewer_bounds[2]-viewer_origin[0],bottom=viewer_bounds[1]-viewer_origin[1],top=viewer_bounds[3]-viewer_origin[1];
  line(sx(left),sy(bottom),sx(right),sy(bottom),2,0x376c7d);line(sx(left),sy(top),sx(right),sy(top),2,0x376c7d);line(sx(left),sy(bottom),sx(left),sy(top),2,0x376c7d);line(sx(right),sy(bottom),sx(right),sy(top),2,0x376c7d);
 }
 if(route_display.status==WALK_READY)for(unsigned i=1;i<route_display.count;i++){struct walk_point a=route_display.points[i-1],b=route_display.points[i];line(sx(a.x),sy(a.y),sx(b.x),sy(b.y),7,0xffffff);line(sx(a.x),sy(a.y),sx(b.x),sy(b.y),4,0x008eaf);}
 if(route_display.status==WALK_READY&&route_step<route_display.steps){const struct walk_direction*d=&route_display.directions[route_step];for(unsigned i=d->first+1;i<=d->last;i++){struct walk_point a=route_display.points[i-1],b=route_display.points[i];line(sx(a.x),sy(a.y),sx(b.x),sy(b.y),8,0xffffff);line(sx(a.x),sy(a.y),sx(b.x),sy(b.y),5,0xe47a22);}}
 for(unsigned i=0;i<2;i++)if(route_have&(1u<<i)){int x=sx(route_ends[i].x),y=sy(route_ends[i].y);if(x>=10&&x<W-10&&y>=TOP+10&&y<(int)BOTTOM-10){fill(x-9,y-9,19,19,i?0xe75a63:0x169c70);text(x-5,y+5,13,0xffffff,i?"B":"A");}}
}
static void route_draw_panel(void){
 char label[160];
 if(route_chooser){fill(6,TOP+6,W-12,BOTTOM-TOP-12,0x102c3a);text(18,TOP+35,20,0xe9f7fb,route_endpoint_target==1?"Choose start":"Choose destination");text(W-39,TOP+35,24,0x92e3e0,"×");
  const char*choices[]={"Search addresses and places","Choose a saved place","Choose on map"};for(unsigned i=0;i<3;i++){fill(12,TOP+64+i*56,W-24,44,0x183c4a);text(22,TOP+92+i*56,16,0x92e3e0,choices[i]);}return;}
 if(route_steps){
  int top=TOP+6;fill(6,top,W-12,BOTTOM-top-6,0x102c3a);fill(6,top,W-12,2,0x34cddd);text(16,top+26,20,0xe9f7fb,"Walking directions");text(W-39,top+26,24,0x92e3e0,"×");
  for(unsigned row=0;row<route_rows()&&route_offset+row<route_display.steps;row++){unsigned i=route_offset+row;const struct walk_direction*d=&route_display.directions[i];int y=top+48+row*54;fill(12,y,W-24,50,i==route_step?0x286376:0x183c4a);snprintf(label,sizeof(label),"%u. %s",i+1,walk_action(d->kind));clipped_text(20,y+18,14,0xe9f7fb,label,W-90,false);snprintf(label,sizeof(label),"%.0f m",d->cm/100.);text(W-77,y+18,13,0x91b5c5,label);clipped_text(20,y+39,15,0x92e3e0,d->name[0]?d->name:"Chosen endpoint",W-40,false);}
  text(18,BOTTOM-18,14,0x92e3e0,"Previous");text(W/3+8,BOTTOM-18,14,0x92e3e0,"Fit route");text(2*W/3+16,BOTTOM-18,14,0x92e3e0,"Next");return;
 }
 int top=BOTTOM-ROUTE_PANEL;fill(6,top,W-12,ROUTE_PANEL-6,0x102c3a);fill(6,top,W-12,2,0x34cddd);text(16,top+24,18,0xe9f7fb,"Walking route");text(W-180,top+24,13,0x92e3e0,"Save");text(W-110,top+24,13,0x92e3e0,"Walks");text(W-39,top+24,24,0x92e3e0,"×");
 const char*status=route_pick==1?"Tap the map to choose start":route_pick==2?"Tap the map to choose destination":route_busy||route_step_pending?"Calculating offline…":route_display.status==WALK_NO_PATH?"No connected walking route":route_display.status==WALK_OUTSIDE?"Outside imported walking coverage":route_display.status==WALK_TOO_FAR?"More than 100 m from supported paths":route_display.status==WALK_CAPACITY?"Route exceeds directions capacity":route_display.status==WALK_BAD_GRAPH?"Walking data damaged · reinstall region":viewer_routing_paged?"Full imported region · choose endpoints":"Local walking area · choose endpoints";
 if(route_busy||route_step_pending){snprintf(label,sizeof(label),"Calculating offline · %u nodes checked",route_display.visited);status=label;}
 if(route_display.status==WALK_READY){snprintf(label,sizeof(label),"%.0f m · ~%.0f min at 5 km/h · snaps %.0f/%.0f m",route_display.cm/100.,ceil(route_display.cm/8333.333),route_display.snap_start_cm/100.,route_display.snap_end_cm/100.);if(route_step<route_display.steps){const struct walk_direction*d=&route_display.directions[route_step];snprintf(label,sizeof(label),"%u. %s %s",route_step+1,walk_action(d->kind),d->name);}status=label;}
 if(route_map_changed&&route_display.status==WALK_READY)status="Map updated · fresh directions ready";
 clipped_text(16,top+43,12,0x91b5c5,status,W-30,false);
 for(unsigned i=0;i<2;i++){int x=12+i*(W/2-2);fill(x,top+50,W/2-20,32,route_pick==i+1?0x286376:0x183c4a);snprintf(label,sizeof(label),"%s: %s",i?"To":"Start",selected_feature?"use this place":(route_have&(1u<<i))?route_labels[i]:"choose");clipped_text(x+8,top+72,13,0x92e3e0,label,W/2-36,false);}
 fill(12,top+88,W/2-20,34,0x245566);text(22,top+111,15,0x92e3e0,"Plan walk");fill(W/2+10,top+88,W/2-22,34,0x183c4a);text(W/2+20,top+111,15,0x92e3e0,route_busy?"Cancel":"Clear");
 const char*buttons[]={"Swap","Fit route","Steps"};for(unsigned i=0;i<3;i++){int x=12+i*(W-24)/3;bool enabled=i==0?route_have==3:route_display.status==WALK_READY;fill(x,top+128,(W-30)/3,34,enabled?0x183c4a:0x152b35);text(x+10,top+151,14,enabled?0x92e3e0:0x758b96,buttons[i]);}
}
static bool route_valid(const struct walk_result*r){
 if(r->count>WALK_PATH||r->steps>WALK_STEPS||r->status>WALK_OUTSIDE)return false;
 if(r->status!=WALK_READY)return !r->count&&!r->steps;
 if(!r->count||!r->steps)return false;uint64_t cm=0;unsigned at=0;
 for(unsigned i=0;i<r->steps;i++){const struct walk_direction*d=&r->directions[i];if(d->first!=at||d->last<at||d->last>=r->count||d->kind>WALK_ARRIVE||!memchr(d->name,0,WALK_NAME))return false;at=d->last;cm+=d->cm;if(i+1==r->steps&&(d->kind!=WALK_ARRIVE||d->first!=d->last||d->cm))return false;}
 return at==r->count-1&&cm==r->cm;
}
static void route_reply(void){
 struct map_store_page*p=(void*)map_store_control;route_busy=false;
 if(p->route_reply==route_revision){
  const struct walk_result*r=(void*)map_store_bytes;
  if(p->result||p->length!=sizeof(*r)||r->revision!=route_revision||!route_valid(r)){memset(&route_display,0,sizeof(route_display));route_display.status=WALK_BAD_GRAPH;route_step_pending=false;}
  else {memcpy(&route_display,r,sizeof(route_display));route_elapsed=p->route_us;route_step_pending=r->status==WALK_WORK;if(r->status==WALK_READY)route_fit(0,r->count-1);}
 }
 if(address_pending_command){unsigned c=address_pending_command,r=address_pending_region;address_pending_command=0;storage_request(c,r);}
 else {route_poll();address_poll();if(!route_busy&&!route_step_pending)spatial_maybe();}
 if(!route_busy||us()-route_draw_at>100000){route_draw_at=us();changed=true;draw();}
}
