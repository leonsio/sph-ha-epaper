#pragma once
#include <algorithm>
#include <array>
#include <cctype>
#include <cstdint>
#include <cstdio>
#include <map>
#include <string>
#include <vector>

namespace screensaver_ui {
inline std::string tomorrow(int year, int month, int day) {
  const int lengths[]={31,28,31,30,31,30,31,31,30,31,30,31};
  const int length=lengths[month-1]+(month==2 && year%4==0 && (year%100!=0 || year%400==0));
  if(++day>length){day=1;if(++month>12){month=1;++year;}}
  char out[24];std::snprintf(out,sizeof(out),"%04d-%02d-%02d",year,month,day);return out;
}
inline bool fresh(int64_t now, int64_t timestamp) {
  return timestamp>0 && now-timestamp>=-60 && now-timestamp<=180;
}
inline bool pickup_due(const std::string &date, int days, const std::string &next_day, bool same_day) {
  return date.empty() ? same_day && days==1 : date==next_day;
}
inline std::string lower(std::string value) {
  for(char &c:value)c=std::tolower(static_cast<unsigned char>(c));
  return value;
}
// Prefer the stable WCS 3.x ID; old HA payloads still use the name.
enum class WasteKind { Unknown, Rest, Bio, Paper, Recycling, Garden };
inline WasteKind waste_kind(const std::string &type_id, const std::string &name) {
  if(type_id=="general_waste")return WasteKind::Rest;
  if(type_id=="organic" || type_id=="food_waste")return WasteKind::Bio;
  if(type_id=="paper")return WasteKind::Paper;
  if(type_id=="recyclables" || type_id=="plastic" || type_id=="cartons")return WasteKind::Recycling;
  if(type_id=="garden_waste")return WasteKind::Garden;
  if(!type_id.empty() && type_id.rfind("legacy_",0)!=0)return WasteKind::Unknown;
  const auto key=lower(name);
  auto has=[&](const char *part){return key.find(part)!=std::string::npos;};
  if(has("papier") || has("pappe") || has("blaue tonne") || has("paper") ||
     has("cardboard") || has("blue bin"))return WasteKind::Paper;
  if(has("gelb") || has("wertstoff") || has("recycling"))return WasteKind::Recycling;
  if(has("grün") || has("gruen") || has("garten") || has("garden waste"))return WasteKind::Garden;
  if(has("bio") || has("organic") || has("food waste"))return WasteKind::Bio;
  if(has("rest") || has("hausmüll") || has("hausmuell") ||
     has("general waste") || has("black bin"))return WasteKind::Rest;
  return WasteKind::Unknown;
}
inline bool running(const std::string &state) {
  const auto s=lower(state);
  return s=="running" || s=="run" || s=="starting" || s=="ending" || s=="rinse" ||
      s=="läuft" || s=="ein" || s=="startet" || s=="wird fertig" || s=="spülen";
}
inline bool appliance(const std::string &name) {
  const auto s=lower(name);
  return s.find("geschirr")!=std::string::npos || s.find("wasch")!=std::string::npos ||
      s.find("trockner")!=std::string::npos || s.find("dishwasher")!=std::string::npos ||
      s.find("washing")!=std::string::npos || s.find("dryer")!=std::string::npos;
}
inline std::string signature(const std::vector<std::string> &rows) {
  std::string out;for(const auto &row:rows){out+=row;out+='\n';}return out;
}
inline const char *appliance_icon(const std::string &name) {
  const auto key=lower(name);
  return key.find("trockner")!=std::string::npos || key.find("dryer")!=std::string::npos ? "\U000F0917" :
      (key.find("geschirr")!=std::string::npos || key.find("dishwasher")!=std::string::npos ? "\U000F0AAC" : "\U000F072A");
}
struct Device {
  std::string name,state,eta;
  float progress{-1};
};
struct Plan {
  // Parts 1..4: individual digits; 5: analog hands; 6/7: date/weather;
  // 8/9: left/right hints. Never combine distant parts in one driver update.
  std::array<std::string,9> desired{},painted{};
  std::vector<std::string> waste,devices;
  std::map<std::string,std::string> waste_types;
  std::vector<Device> appliances;
  std::string condition,temperature,waste_date;
  int64_t epoch{0};
  uint16_t pending{0};
  std::string waste_type(const std::string &name) const {
    const auto type=waste_types.find(name);
    return type==waste_types.end()?"":type->second;
  }
  std::string waste_signature() const {
    std::string out;
    for(const auto &name:waste)out+=name+"|"+waste_type(name)+"\n";
    return out;
  }
  void prepare(bool full) {
    pending=0;
    for(unsigned i=0;i<desired.size();++i)
      if(full || desired[i]!=painted[i])pending|=1U<<i;
  }
  bool has(unsigned part) const {return part>=1 && part<=9 && (pending&(1U<<(part-1)));}
  void commit(unsigned part) {
    if(part>=1 && part<=9){painted[part-1]=desired[part-1];pending&=~(1U<<(part-1));}
  }
  void commit_all(){painted=desired;pending=0;}
};
inline Plan plan;
}  // namespace screensaver_ui
