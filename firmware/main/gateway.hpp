#pragma once
#include "esp_crt_bundle.h"
#include "esp_transport_ssl.h"
#include "esp_transport_ws.h"
#include "esp_wifi.h"
#include "lwip/sockets.h"
#include "network.hpp"
#include <cstdio>
#include <cstring>

// The only remote address comes from the authenticated HTTPS profile.
// Ten microphone frames can be in flight while the speaker catches up.
class Gateway {
    esp_transport_handle_t tls=nullptr,ws=nullptr;
    wifi_ps_type_t ps=WIFI_PS_MIN_MODEM;
    bool changed=false;
    int sent=0;
public:
    static constexpr int lead=10;
    ~Gateway(){
        if(ws){esp_transport_close(ws);esp_transport_destroy(ws);}
        if(tls)esp_transport_destroy(tls);
        if(changed)esp_wifi_set_ps(ps);
    }
    const char *open(bool check=false){
        if(!net::ready())return "Check Wi-Fi";
        if(!net::token())return "Check pairing";
        if(esp_wifi_get_ps(&ps)==ESP_OK)changed=esp_wifi_set_ps(WIFI_PS_NONE)==ESP_OK;
        tls=esp_transport_ssl_init();
        if(!tls)return "Memory low";
        esp_transport_ssl_crt_bundle_attach(tls,esp_crt_bundle_attach);
        ws=esp_transport_ws_init(tls);
        if(!ws)return "Memory low";
        esp_transport_ws_set_path(ws,"/api/voice");
        char auth[155];
        snprintf(auth,sizeof(auth),"Bearer %s",net::token());
        if(esp_transport_ws_set_auth(ws,auth)!=ESP_OK ||
           (check && esp_transport_ws_set_headers(ws,"X-Minute-Check: 1\r\n")!=ESP_OK))return "Link error";
        if(esp_transport_connect(ws,net::host(),443,11000)!=0)
            return esp_transport_ws_get_upgrade_request_status(ws)==401?"Check token":"Vercel offline";
        int sock=esp_transport_get_socket(tls),one=1;
        if(sock>=0)setsockopt(sock,IPPROTO_TCP,TCP_NODELAY,&one,sizeof(one));
        return nullptr;
    }
    bool frame(bool stop,const int16_t *mic,void *reply){
        char buf[961];
        buf[0]=stop?1:0;
        memcpy(buf+1,mic,960);
        if(esp_transport_write(ws,buf,sizeof(buf),1200)!=sizeof(buf))return false;
        if(++sent<=lead){memset(reply,0,sizeof(buf));return true;}
        for(int received=0;received<961;){
            int n=esp_transport_read(ws,static_cast<char*>(reply)+received,961-received,1500);
            if(n<=0 || esp_transport_ws_get_read_opcode(ws)!=WS_TRANSPORT_OPCODES_BINARY ||
                esp_transport_ws_get_read_payload_len(ws)!=961)return false;
            received+=n;
        }
        return true;
    }
};
