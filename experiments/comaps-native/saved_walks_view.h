/* SPDX-License-Identifier: Apache-2.0 */
static void private_walk_save(void){
 if(route_have!=3||route_busy||route_step_pending||private_busy||storage_state||loaded_region>=MAP_REGION_COUNT||!import_regions[loaded_region].present)return;
 if(walks.count>=SAVED_WALK_MAX){private_walk_listing=true;private_begin();if(mp_opened())private_add_pending();return;}
 memset(&private_walk_pending,0,sizeof(private_walk_pending));
 for(unsigned i=0;i<2;i++){private_walk_pending.ends[i*2]=route_ends[i].x+map.origin_x;private_walk_pending.ends[i*2+1]=route_ends[i].y+map.origin_y;memcpy(private_walk_pending.labels[i],route_labels[i],64);}
 private_walk_pending.region=loaded_region;private_walk_pending.version=import_regions[loaded_region].version;memcpy(private_walk_pending.graph,viewer_walk_digest,32);memcpy(private_walk_pending.identity,import_regions[loaded_region].identity,16);
 private_walk_naming=true;private_begin();if(mp_opened())private_add_pending();changed=true;
}
static void route_restore_walk(void){
 if(!private_walk_target||!mp_opened()||private_walk_target>walks.count||private_busy||storage_state||spatial_loading)return;
 const struct saved_walk*w=&walks.items[private_walk_target-1];private_walk_target=0;
 if(w->region!=loaded_region||!viewer_routing||!import_regions[w->region].present||memcmp(w->identity,import_regions[w->region].identity,16)){
  private_mode=7;private_status="This walk's region is unavailable";changed=true;return;
 }
 for(unsigned i=0;i<2;i++){route_ends[i]=(struct walk_point){w->ends[i*2]-map.origin_x,w->ends[i*2+1]-map.origin_y};memcpy(route_labels[i],w->labels[i],64);}
 route_have=3;route_open=true;private_mode=0;private_viewed=0;route_begin();route_map_changed=w->version!=import_regions[w->region].version||memcmp(w->graph,viewer_walk_digest,32);changed=true;
}
static void private_walk_choose(unsigned i){
 if(i>=walks.count||!mp_opened()||private_busy)return;const struct saved_walk*w=&walks.items[i];
 if(!import_regions[w->region].present||memcmp(w->identity,import_regions[w->region].identity,16)){private_status="Install this walk's region first";changed=true;return;}
 private_walk_target=i+1;private_mode=0;
 if(w->region!=loaded_region)storage_request(MAP_STORE_LOAD,w->region);else route_restore_walk();
}
static void private_walk_draw(void){
 text(12,TOP+30,21,0xe9f7fb,"Saved walks");text(W-130,TOP+29,13,0x92e3e0,"Places");text(W-32,TOP+31,25,0x92e3e0,"×");
 if(!walks.count)text(12,TOP+94,16,0x91b5c5,"Choose endpoints, then Save a walk");
 for(unsigned row=0;row<private_rows()&&row+private_offset<walks.count;row++){unsigned i=row+private_offset;int y=TOP+62+row*48;const struct saved_walk*w=&walks.items[i];
  fill(8,y,W-16,44,i==private_cursor?0x183c4a:0x102433);clipped_text(16,y+22,17,0xe9f7fb,w->name,W-70,false);text(16,y+39,12,0x91b5c5,"Recalculate with installed map");text(W-32,y+31,24,0xffa6ad,"×");}
 clipped_text(12,BOTTOM-12,13,0x91b5c5,private_status,W-30,false);
}
static bool private_walk_button(void){
 if(my<TOP)return true;
 if(my<TOP+46){if(mx>=W-45)private_mode=0;else if(mx>=W-145){private_mode=1;private_cursor=private_offset=0;}changed=true;return true;}
 if(my>=TOP+62&&my<(int)BOTTOM-42){unsigned i=private_offset+(my-TOP-62)/48;if(i<walks.count){private_cursor=i;
  if(mx>=W-45){memmove(walks.items+i,walks.items+i+1,(walks.count-i-1)*sizeof(struct saved_walk));private_wipe(&walks.items[--walks.count],sizeof(struct saved_walk));private_offset=private_cursor=0;private_commit(false);}
  else private_walk_choose(i);
 }}changed=true;return true;
}
