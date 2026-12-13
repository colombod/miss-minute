#pragma once
#include "wifi_profiles.hpp"
#include <cctype>
#include <string>

namespace net {
inline bool valid_origin(const char *s){
    constexpr char suffix[]=".vercel.app";
    size_t n=strlen(s);
    if(n<=8+strlen(suffix)||strncmp(s,"https://",8)||strcmp(s+n-strlen(suffix),suffix))return false;
    for(const char *c=s+8; c<s+n-strlen(suffix); ++c)
        if(!islower((unsigned char)*c)&&!isdigit((unsigned char)*c)&&*c!='-')return false;
    return true;
}
inline bool valid_token(const char *s){
    if(strncmp(s,"mma1.miss-minute.",17)||strlen(s)!=136||s[49]!='.')return false;
    for(int i=17;i<49;i++)if(!isxdigit((unsigned char)s[i]))return false;
    for(int i=50;i<136;i++)if(!isalnum((unsigned char)s[i])&&s[i]!='-'&&s[i]!='_')return false;
    return true;
}
inline int hex(char c){
    if(c>='0'&&c<='9')return c-'0';
    if(c>='A'&&c<='F')return c-'A'+10;
    if(c>='a'&&c<='f')return c-'a'+10;
    return -1;
}
inline bool decode(const char *value,char *dest,size_t cap){
    size_t n=0;
    while(*value){
        unsigned char c=*value++;
        if(c=='+')c=' ';
        else if(c=='%'){
            if(!value[0]||!value[1]||hex(value[0])<0||hex(value[1])<0)return false;
            c=16*hex(value[0])+hex(value[1]);value+=2;
        }
        if(c<32 || c==127 || n+1>=cap)return false;
        dest[n++]=c;
    }
    dest[n]=0;
    return true;
}
inline std::string escape(const char *s){
    std::string out;
    for(;*s;++s){
        switch(*s){
        case '&':out+="&amp;";break;
        case '<':out+="&lt;";break;
        case '>':out+="&gt;";break;
        case '"':out+="&quot;";break;
        case 39:out+="&#39;";break;
        default:if((unsigned char)*s>=32)out+=*s;
        }
    }
    return out;
}

enum class Edit { Invalid, Full, Join, Store, Password, Forget };

inline Edit parse_setup(char *form,const char *nonce,const Profiles &saved,Config &next){
    char check[33]={},nearby[33]={},action[12]={},confirm[5]={};
    char *ctx=nullptr;
    for(char *part=strtok_r(form,"&",&ctx);part;part=strtok_r(nullptr,"&",&ctx)){
        char *v=strchr(part,'=');
        if(!v)return Edit::Invalid;
        *v++=0;
        auto get=[&](auto &dst){return decode(v,dst,sizeof(dst));};
        bool ok=!strcmp(part,"nonce")?get(check):!strcmp(part,"action")?get(action):
            !strcmp(part,"nearby")?get(nearby):!strcmp(part,"ssid")?get(next.ssid):
            !strcmp(part,"pass")?get(next.pass):!strcmp(part,"origin")?get(next.origin):
            !strcmp(part,"token")?get(next.token):!strcmp(part,"confirm")&&get(confirm);
        if(!ok)return Edit::Invalid;
    }
    if(!*check || strcmp(nonce,check))return Edit::Invalid;
    if(!*next.ssid)strcpy(next.ssid,nearby);
    int i=saved.find(next.ssid);
    if(!strcmp(action,"forget"))
        return i>=0 && !strcmp(confirm,"yes")?Edit::Forget:Edit::Invalid;
    if(!strcmp(action,"password"))
        return i>=0 && strlen(next.pass)>=8 && strlen(next.pass)<=63?Edit::Password:Edit::Invalid;
    if(!strcmp(action,"connect")){
        if(i<0)return Edit::Invalid;
        next=saved.select(next.ssid);
        return Edit::Join;
    }
    bool later=!strcmp(action,"later");
    if((!later && strcmp(action,"join"))||!*next.ssid)return Edit::Invalid;
    if(i<0 && saved.count()>=Profiles::limit)return Edit::Full;
    if(i>=0 && !*next.pass)strcpy(next.pass,saved.items[i].pass);
    if(!*next.token&&!strcmp(saved.origin,next.origin))strcpy(next.token,saved.token);
    if(strlen(next.pass)<8||strlen(next.pass)>63||!valid_origin(next.origin)||!valid_token(next.token))return Edit::Invalid;
    return later?Edit::Store:Edit::Join;
}
inline bool edit_profiles(Profiles &list,Edit action,const Config &next){
    if(action==Edit::Forget)return list.forget(next.ssid);
    if(action!=Edit::Password && action!=Edit::Store)return false;
    if(!list.put(next.ssid,next.pass))return false;
    if(action==Edit::Store){
        strcpy(list.origin,next.origin);
        strcpy(list.token,next.token);
    }
    return true;
}
inline std::string phone_page(const Profiles &saved,const std::string &options,const char *nonce,const char *last){
    std::string html=R"html(<!doctype html><html lang="en"><meta charset=utf-8><meta name="viewport" content="width=device-width,initial-scale=1"><title>Miss Minute Wi-Fi</title>
<style>
*{box-sizing:border-box}body{background:#28170f;color:#fff4da;font:16px/1.4 system-ui;margin:0 auto;padding:24px 18px;max-width:480px}
h1,h2,p{margin:0 0 10px}h2{font-size:19px;margin-top:22px}
p,small{color:#edd2b5}small{display:block;font-size:14px}b{color:#fbbb6b;font-size:13px;letter-spacing:2px}
details{border-top:1px solid #74513b}summary{cursor:pointer;padding:15px 0;font-weight:600;overflow-wrap:anywhere}
summary span{color:#ffa44b;font-size:13px;float:right}section{border-radius:16px;padding:0 16px;background:#40271b}
section>details:first-child{border:0}input:not([type=checkbox]),button,select{width:100%;font:inherit;padding:12px;border:0;border-radius:10px;margin:6px 0 14px;background:#fff3db;color:#28170f}
button{color:#28170f;font-weight:650;background:#ffa44b;cursor:pointer}button.outline{color:#ffcb86;background:none;border:1px solid #ce9b66}
button.danger{background:#592e30;color:#ffcccc}input[type=checkbox]{width:19px;height:19px;vertical-align:middle}label{overflow-wrap:anywhere}
</style><b>MISS MINUTE</b><h1>Wi-Fi</h1><p>Stay on Miss-Minute while you set up the badge. Choose a 2.4 GHz network.</p>)html";
    const std::string form=std::string("<form method=post action=/save autocomplete=off><input type=hidden name=nonce value=\"")+nonce+"\">";
    if(saved.count()){
        html+="<h2>Saved networks</h2><section>";
        for(const auto &item:saved.items){
            if(!*item.ssid)break;
            const auto name=escape(item.ssid);
            const auto start=form+"<input type=hidden name=ssid value=\""+name+"\">";
            html+="<details><summary>";
            if(!strcmp(item.ssid,last))html+="<span>Last used</span>";
            html+=name+"</summary>"+start+"<button name=action value=connect>Connect now</button></form>";
            html+=start+R"html(<label>New password<input required type=password name=pass minlength=8 maxlength=63 autocomplete=new-password></label>
<button class=outline name=action value=password>Change password</button></form>)html";
            html+="<details><summary>Forget network</summary>"+start+
                "<label><input required type=checkbox name=confirm value=yes> Remove "+name+" from this badge</label>"
                "<button class=danger name=action value=forget>Forget network</button></form></details></details>";
        }
        html+="</section>";
    }
    html+="<h2>Add a network</h2>"+form;
    html+="<label>Nearby networks<select name=nearby><option value=\"\">Choose a network</option>"+options+"</select></label>";
    html+=R"html(<details><summary>Enter a name manually</summary>
<label>Network name<input name=ssid maxlength=32 autocapitalize=none spellcheck=false></label></details>
<label>Wi-Fi password<input type=password name=pass minlength=8 maxlength=63 autocomplete=new-password></label>
<details><summary>Assistant &middot; )html";
    html+=*saved.token?"paired":"token required";
    html+=R"html(</summary><label>Vercel address<input type=url required name=origin maxlength=120 value=")html";
    html+=escape(saved.origin);
    html+=R"html("></label><label>Assistant token<input type=password name=token maxlength=136 autocomplete=new-password placeholder="Keep existing pairing"></label>
<small>Only use a Miss Minute badge token. Changing servers requires a new token.</small></details>
<button name=action value=join>Connect badge</button>
<button class=outline name=action value=later>Save for later</button>
<small>Save a hotspot before turning it on. The badge tries up to six saved networks automatically. Saving a change closes setup.</small></form></html>)html";
    return html;
}
}
