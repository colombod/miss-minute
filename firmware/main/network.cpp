#include "network.hpp"
#include "esp_crt_bundle.h"
#include "esp_http_client.h"
#include "esp_http_server.h"
#include "esp_netif_sntp.h"
#include "esp_random.h"
#include "esp_wifi.h"
#include "nvs_flash.h"
#include "nvs.h"
#include <atomic>
#include <cstdio>
#include <cstring>
#include <ctime>
#include <cctype>

namespace net {
namespace {
struct Config {
    char ssid[33],pass[65],origin[121],token[161];
};
Config current={"","","https://miss-minute-agent.vercel.app",""};
Config pending{};
std::atomic<bool> connected{false},station{false},updated{false};
bool initialized=false,clockStarted=false;
httpd_handle_t server;
char nonce[33];
constexpr const char *path="/api/turn";
bool valid_origin(const char *s){
    constexpr char suffix[]=".vercel.app";
    size_t n=strlen(s);
    if(n<=8+strlen(suffix)||strncmp(s,"https://",8)||strcmp(s+n-strlen(suffix),suffix))return false;
    for(const char *c=s+8; c<s+n-strlen(suffix); ++c)
        if(!islower((unsigned char)*c)&&!isdigit((unsigned char)*c)&&*c!='-')return false;
    return true;
}
bool valid_token(const char *s){
    if(strncmp(s,"mma1.miss-minute.",17)||strlen(s)!=136||s[49]!='.')return false;
    for(int i=17;i<49;i++)if(!isxdigit((unsigned char)s[i]))return false;
    for(int i=50;i<136;i++)if(!isalnum((unsigned char)s[i])&&s[i]!='-'&&s[i]!='_')return false;
    return true;
}
bool store(const Config &next){
    nvs_handle_t h;
    if(nvs_open("minute",NVS_READWRITE,&h)!=ESP_OK)return false;
    bool ok=nvs_set_blob(h,"profile",&next,sizeof(next))==ESP_OK && nvs_commit(h)==ESP_OK;
    nvs_close(h);
    return ok;
}
void event(void*,esp_event_base_t base,int32_t id,void*){
    if(base==IP_EVENT&&id==IP_EVENT_STA_GOT_IP){
        connected=true;
        if(!clockStarted){
            esp_sntp_config_t c=ESP_NETIF_SNTP_DEFAULT_CONFIG("pool.ntp.org");
            clockStarted=esp_netif_sntp_init(&c)==ESP_OK;
        }
    }
    if(base==WIFI_EVENT&&id==WIFI_EVENT_STA_DISCONNECTED){
        connected=false;
        if(station.load())esp_wifi_connect();
    }
}
bool connect(){
    if(!configured())return true;
    wifi_config_t c={};
    memcpy(c.sta.ssid,current.ssid,strlen(current.ssid));
    memcpy(c.sta.password,current.pass,strlen(current.pass));
    c.sta.threshold.authmode=WIFI_AUTH_WPA2_PSK;
    if(esp_wifi_set_mode(WIFI_MODE_STA)!=ESP_OK ||
       esp_wifi_set_config(WIFI_IF_STA,&c)!=ESP_OK ||esp_wifi_start()!=ESP_OK)return false;
    station=true;
    return esp_wifi_connect()==ESP_OK;
}
void stop_wifi(){
    station=false;
    connected=false;
    esp_wifi_stop();
}
int hex(char c){
    if(c>='0'&&c<='9')return c-'0';
    if(c>='A'&&c<='F')return c-'A'+10;
    if(c>='a'&&c<='f')return c-'a'+10;
    return -1;
}
bool decode(const char *value,char *dest,size_t cap){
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
void headers(httpd_req_t*r){
    httpd_resp_set_hdr(r,"Cache-Control","no-store");
    httpd_resp_set_hdr(r,"Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'");
}
esp_err_t page(httpd_req_t*r){
    headers(r);
    char body[2300];
    int n=snprintf(body,sizeof(body),R"html(<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><title>Miss Minute</title>
<style>body{background:#1d1916;color:#ffefcf;font:17px system-ui;margin:8vw auto;padding:20px;max-width:400px}small{color:#eccf99}input,button{box-sizing:border-box;width:100%%;display:block;font:inherit;padding:12px;border:0;border-radius:8px;margin:6px 0 18px;background:#fff2dc;color:#321b12}button{background:#ffad49;font-weight:bold}</style>
<h1>Miss Minute</h1><p>Connect this badge to a 2.4 GHz WPA2 network and one assistant workspace.</p>
<form method=post action="/save" autocomplete=off><input type=hidden name=nonce value="%s">
<label>Wi-Fi network<input required name=ssid maxlength=32></label>
<label>Wi-Fi password<input type=password name=pass maxlength=63 autocomplete=new-password></label>
<label>Vercel origin<input type=url required name=origin maxlength=120 value="%s"></label>
<label>Assistant API token<input type=password name=token maxlength=136 autocomplete=new-password placeholder="%s"></label>
<small>Leave a secret blank to keep it for the same network or server. Use the badge token, never your OpenAI key.</small>
<button>Save and reconnect</button></form>)html",nonce,current.origin,*current.token?"Already paired":"Paste your badge token");
    if(n<0||n>=int(sizeof(body)))return ESP_FAIL;
    return httpd_resp_send(r,body,n);
}
esp_err_t save(httpd_req_t*r){
    headers(r);
    auto invalid=[&](){return httpd_resp_send_err(r,HTTPD_400_BAD_REQUEST,"Check the network, WPA2 password, HTTPS Vercel origin and assistant token.");};
    char form[1400]={};
    if(updated||!r->content_len||r->content_len>=sizeof(form))return invalid();
    unsigned got=0;
    while(got<r->content_len){
        int n=httpd_req_recv(r,form+got,r->content_len-got);
        if(n<=0)return invalid();
        got+=n;
    }
    Config next={};
    char check[33]={};
    char *ctx=nullptr;
    for(char *part=strtok_r(form,"&",&ctx);part;part=strtok_r(nullptr,"&",&ctx)){
        char *v=strchr(part,'=');
        if(!v)return invalid();
        *v++=0;
        if(!strcmp(part,"nonce")){if(!decode(v,check,sizeof(check)))return invalid();}
        else if(!strcmp(part,"ssid")){if(!decode(v,next.ssid,sizeof(next.ssid)))return invalid();}
        else if(!strcmp(part,"pass")){if(!decode(v,next.pass,sizeof(next.pass)))return invalid();}
        else if(!strcmp(part,"origin")){if(!decode(v,next.origin,sizeof(next.origin)))return invalid();}
        else if(!strcmp(part,"token")){if(!decode(v,next.token,sizeof(next.token)))return invalid();}
    }
    if(!*next.pass&&!strcmp(current.ssid,next.ssid))strcpy(next.pass,current.pass);
    if(!*next.token&&!strcmp(current.origin,next.origin))strcpy(next.token,current.token);
    if(strcmp(check,nonce)||!*next.ssid||strlen(next.pass)<8||strlen(next.pass)>63||
       !valid_origin(next.origin)||!valid_token(next.token))return invalid();
    if(!store(next))return httpd_resp_send_err(r,HTTPD_500_INTERNAL_SERVER_ERROR,"Could not save settings.");
    pending=next;
    auto rc=httpd_resp_sendstr(r,"Saved. Reconnecting now. Check the badge for connection status.");
    updated=true;
    return rc;
}
}
bool configured(){return current.ssid[0]&&current.token[0];}
bool ready(){return connected && time(nullptr)>1735689600;}
const char *state(){
    if(!initialized)return "Settings error";
    if(!configured())return current.token[0]?"USB  /  Paired":"USB  /  Setup";
    if(!connected)return "Joining Wi-Fi";
    return ready()?"Wi-Fi  /  TLS":"Syncing clock";
}
bool init(){
    if(nvs_flash_init()!=ESP_OK)return false;
    nvs_handle_t h;
    if(nvs_open("minute",NVS_READONLY,&h)==ESP_OK){
        Config data={};
        size_t n=sizeof(data);
        bool read=nvs_get_blob(h,"profile",&data,&n)==ESP_OK;
        nvs_close(h);
        if(read && n==sizeof(data) && !data.origin[120]&&!data.ssid[32]&&!data.pass[64]&&!data.token[160]
           && valid_origin(data.origin)&&valid_token(data.token))current=data;
    }
    if(esp_netif_init()!=ESP_OK||esp_event_loop_create_default()!=ESP_OK)return false;
    if(!esp_netif_create_default_wifi_sta()||!esp_netif_create_default_wifi_ap())return false;
    wifi_init_config_t cfg=WIFI_INIT_CONFIG_DEFAULT();
    cfg.nvs_enable=0;
    if(esp_wifi_init(&cfg)!=ESP_OK||esp_wifi_set_storage(WIFI_STORAGE_RAM)!=ESP_OK)return false;
    if(esp_event_handler_register(WIFI_EVENT,WIFI_EVENT_STA_DISCONNECTED,event,nullptr)!=ESP_OK||
       esp_event_handler_register(IP_EVENT,IP_EVENT_STA_GOT_IP,event,nullptr)!=ESP_OK)return false;
    initialized=true;
    return connect();
}
bool pair(const char *token){
    if(!initialized||!valid_token(token)||server||*current.token)return false;
    Config next=current;
    strcpy(next.token,token);
    if(!store(next))return false;
    current=next;
    return true;
}
bool start_setup(char *panel,unsigned len){
    if(!initialized||server)return false;
    stop_wifi();
    updated=false;
    wifi_config_t ap={};
    strcpy((char*)ap.ap.ssid,"Miss-Minute");
    ap.ap.max_connection=1;
    ap.ap.channel=6;ap.ap.authmode=WIFI_AUTH_WPA2_PSK;
    const char chars[]="ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
    for(int i=0;i<12;i++)ap.ap.password[i]=chars[esp_random()%32];
    snprintf(nonce,sizeof(nonce),"%08lx%08lx%08lx%08lx",(unsigned long)esp_random(),(unsigned long)esp_random(),(unsigned long)esp_random(),(unsigned long)esp_random());
    if(esp_wifi_set_mode(WIFI_MODE_AP)!=ESP_OK||esp_wifi_set_config(WIFI_IF_AP,&ap)!=ESP_OK||esp_wifi_start()!=ESP_OK)return false;
    httpd_config_t cfg=HTTPD_DEFAULT_CONFIG();
    cfg.stack_size=8192;
    if(httpd_start(&server,&cfg)!=ESP_OK)return false;
    httpd_uri_t home={}; home.uri="/";home.method=HTTP_GET;home.handler=page;
    httpd_uri_t post={}; post.uri="/save";post.method=HTTP_POST;post.handler=save;
    if(httpd_register_uri_handler(server,&home)!=ESP_OK||httpd_register_uri_handler(server,&post)!=ESP_OK)return false;
    snprintf(panel,len,"Join Miss-Minute\n%s\n\nhttp://192.168.4.1\n\nTap to close",ap.ap.password);
    return true;
}
bool has_update(){return updated;}
void stop_setup(){
    if(server){httpd_stop(server);server=nullptr;}
    stop_wifi();
    if(updated)current=pending;
    updated=false;
    connect();
}
int turn(int16_t *audio,unsigned samples,unsigned capacity){
    if(!ready())return -1;
    char url[150],auth[180];
    snprintf(url,sizeof(url),"%s%s",current.origin,path);
    snprintf(auth,sizeof(auth),"Bearer %s",current.token);
    esp_http_client_config_t cfg={};
    cfg.url=url;cfg.crt_bundle_attach=esp_crt_bundle_attach;
    cfg.method=HTTP_METHOD_POST;cfg.timeout_ms=45000;
    bool binary=false;
    cfg.user_data=&binary;
    cfg.event_handler=[](esp_http_client_event_t *e)->esp_err_t{
        if(e->event_id==HTTP_EVENT_ON_HEADER && e->header_key && e->header_value &&
           !strcasecmp(e->header_key,"Content-Type"))
            *static_cast<bool*>(e->user_data)=!strncasecmp(e->header_value,"application/octet-stream",24);
        return ESP_OK;
    };
    cfg.disable_auto_redirect=true;
    auto client=esp_http_client_init(&cfg);
    if(!client)return -2;
    auto finish=[&](int result){esp_http_client_close(client);esp_http_client_cleanup(client);return result;};
    esp_http_client_set_header(client,"Authorization",auth);
    esp_http_client_set_header(client,"Content-Type","application/octet-stream");
    if(esp_http_client_open(client,2*samples)!=ESP_OK)return finish(-2);
    char *buf=(char*)audio;
    for(unsigned sent=0;sent<2*samples;){
        int n=esp_http_client_write(client,buf+sent,2*samples-sent);
        if(n<=0)return finish(-2);
        sent+=n;
    }
    auto size=esp_http_client_fetch_headers(client);
    int status=esp_http_client_get_status_code(client);
    if(status!=200)return finish(status>0?-status:-2);
    if(!binary || size<0 || size>capacity*2)return finish(-3);
    int total=0;
    while(total<int(capacity*2)){
        int n=esp_http_client_read(client,buf+total,capacity*2-total);
        if(n<0)return finish(-3);
        if(!n)break;
        total+=n;
    }
    if(!total||total%2||!esp_http_client_is_complete_data_received(client))return finish(-3);
    return finish(total/2);
}
}
