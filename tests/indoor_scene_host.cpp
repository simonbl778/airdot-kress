#include "indoor_scene_fixture.h"
#include <iostream>
#include <iomanip>
#include <algorithm>

#ifdef INDOOR_PREVIEW_FONTS
#include "generated_fonts.h"
#else
inline AirDot::indoor::Fonts preview_fonts() {
  static const lv_font_t fonts[] = {{"large",94},{"unit",47},{"secondary",38},
      {"metric",38},{"ring",28},{"status",28},{"small",23}};
  return {&fonts[0],&fonts[1],&fonts[2],&fonts[3],&fonts[4],&fonts[5],&fonts[6]};
}
#endif

inline lv_layer_t draw(AirDot::indoor::Scene &scene, lv_obj_t &root, const AirDot::indoor::Frame &frame) {
  scene.update(&root,frame,preview_fonts());
  lv_layer_t layer;
  lv_event_t event{&root,&layer};
  root.callback(&event);
  return layer;
}
inline int count(const lv_layer_t &layer,const char *kind) {
  return std::count_if(layer.draws.begin(),layer.draws.end(),[&](const Draw &d){return d.kind==kind;});
}
inline bool has_text(const lv_layer_t &layer,const char *value) {
  return std::any_of(layer.draws.begin(),layer.draws.end(),[&](const Draw &d){return d.text==value;});
}
int main(int argc,char **argv) {
  assert(argc>=2);
  using namespace AirDot::indoor;
  std::string mode(argv[1]);
  Scene scene; lv_obj_t root;
  if(mode=="cache") {
    auto f=fixture_frame("missing");
    scene.update(&root,f,preview_fonts());
    const int invalidations=root.invalidations;
    for(int i=0;i<1000;++i) scene.update(&root,f,preview_fonts());
    assert(root.registrations==1 && root.invalidations==invalidations);
    f.dark=false; scene.update(&root,f,preview_fonts());
    assert(root.invalidations==invalidations+1);
  } else if(mode=="ring") {
    for(auto name:{"good","poor","critical","all","pv","pv-stale","missing","warmup","light"}) {
      auto layer=draw(scene,root,fixture_frame(name));
      assert(count(layer,"arc")==5);
      for(auto &d:layer.draws) if(d.kind=="arc") assert(d.radius==230 && (d.width==13 || d.width==20));
    }
  } else if(mode=="priority") {
    auto layer=draw(scene,root,fixture_frame("poor-pv"));
    assert(has_text(layer,"1200") && has_text(layer,"CO₂") && has_text(layer,"ppm"));
    assert(!has_text(layer,"72 %") && !has_text(layer,"23.1"));
    assert(count(layer,"line")>20);
  } else if(mode=="battery") {
    auto layer=draw(scene,root,fixture_frame("pv"));
    assert(has_text(layer,"72 %") && has_text(layer,"PV / 6 h"));
    assert(count(layer,"rect")==3 && has_text(layer,"23.1") && has_text(layer,"56 %"));
    layer=draw(scene,root,fixture_frame("pv-stale"));
    assert(has_text(layer,"-- %") && !has_text(layer,"0 %"));
    auto f=fixture_frame("pv"); f.pv_percent=0;
    layer=draw(scene,root,f); assert(has_text(layer,"0 %") && count(layer,"rect")==2);
    f.pv_percent=100;
    layer=draw(scene,root,f); assert(has_text(layer,"100 %") && count(layer,"rect")==3);
  } else if(mode=="bounds") {
    for(auto name:{"good","poor","critical","all","pv","pv-stale","missing","warmup","light"}) {
      auto layer=draw(scene,root,fixture_frame(name));
      for(auto &d:layer.draws) {
        if(d.kind=="text" || d.kind=="rect")
          assert(d.area.x1>=0 && d.area.y1>=0 && d.area.x2<480 && d.area.y2<480);
        if(d.kind=="line")
          assert(d.p1.x>=0 && d.p1.y>=0 && d.p1.x<480 && d.p1.y<480 &&
                 d.p2.x>=0 && d.p2.y>=0 && d.p2.x<480 && d.p2.y<480);
      }
    }
  } else if(mode=="json") {
    assert(argc==3);
    auto f=fixture_frame(argv[2]);
    auto layer=draw(scene,root,f);
    std::cout<<"{\"dark\":"<<(f.dark?"true":"false")<<",\"draws\":[";
    bool first=true;
    for(auto &d:layer.draws) {
      if(!first) std::cout<<','; first=false;
      std::cout<<"{\"kind\":"<<std::quoted(d.kind)<<",\"color\":"<<d.color
        <<",\"text\":"<<std::quoted(d.text)<<",\"font\":"<<std::quoted(d.font?d.font->name:"")
        <<",\"align\":"<<int(d.align)<<",\"area\":["<<d.area.x1<<','<<d.area.y1<<','<<d.area.x2<<','<<d.area.y2
        <<"],\"p1\":["<<d.p1.x<<','<<d.p1.y<<"],\"p2\":["<<d.p2.x<<','<<d.p2.y
        <<"],\"radius\":"<<d.radius<<",\"width\":"<<d.width<<",\"start\":"<<d.start
        <<",\"end\":"<<d.end<<",\"outline\":"<<(d.outline?"true":"false")<<'}';
    }
    std::cout<<"]}\n";
  } else return 1;
}
