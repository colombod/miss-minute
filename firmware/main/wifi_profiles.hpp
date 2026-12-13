#pragma once
#include <cstddef>
#include <cstring>

namespace net {
// Keep the 0.4.1 layout for migration. Only the new profile set is authoritative
// once written. Slot zero is the preferred network on boot.
struct Config {char ssid[33],pass[65],origin[121],token[161];};
struct Network {char ssid[33],pass[65];};
static_assert(sizeof(Config)==380 && sizeof(Network)==98);
struct Profiles {
    static constexpr unsigned limit=6;
    char origin[121],token[161];
    Network items[limit];

    unsigned count()const{
        unsigned n=0;
        while(n<limit && *items[n].ssid)++n;
        return n;
    }
    int find(const char *ssid)const{
        for(unsigned i=0;i<count();++i)if(!strcmp(items[i].ssid,ssid))return int(i);
        return -1;
    }
    bool forget(const char *ssid){
        int i=find(ssid);
        if(i<0)return false;
        for(unsigned j=i+1;j<limit;++j)items[j-1]=items[j];
        items[limit-1]={};
        return true;
    }
    bool put(const char *ssid,const char *pass,bool prefer=false){
        if(!*ssid||strlen(ssid)>32||strlen(pass)<8||strlen(pass)>63)return false;
        Network item{};
        strcpy(item.ssid,ssid);
        strcpy(item.pass,pass);
        int i=find(ssid);
        if(i<0 && count()==limit)return false;
        if(prefer){
            if(i>=0)forget(item.ssid);
            for(unsigned j=count();j>0;--j)items[j]=items[j-1];
            i=0;
        }
        items[i<0?count():unsigned(i)]=item;
        return true;
    }
    Config select(const char *ssid=nullptr)const{
        Config next{};
        strcpy(next.origin,origin);
        strcpy(next.token,token);
        int i=ssid?find(ssid):-1;
        const Network &net=items[i<0?0:i];
        strcpy(next.ssid,net.ssid);
        strcpy(next.pass,net.pass);
        return next;
    }
    Config following(const char *ssid)const{
        unsigned n=count();
        if(!n)return select();
        return select(items[unsigned(find(ssid)+1)%n].ssid);
    }
    bool valid()const{
        if(origin[120]||token[160])return false;
        for(unsigned i=0;i<limit;++i){
            const auto &n=items[i];
            if(n.ssid[32]||n.pass[64])return false;
            if(*n.ssid && (find(n.ssid)!=int(i)||strlen(n.pass)<8||strlen(n.pass)>63))return false;
        }
        return true;
    }
    static Profiles migrate(const Config &profile,const Network (&legacy)[3]){
        Profiles result{};
        strcpy(result.origin,profile.origin);
        strcpy(result.token,profile.token);
        result.put(profile.ssid,profile.pass);
        for(const auto &n:legacy)
            if(!n.ssid[32]&&!n.pass[64]&&result.find(n.ssid)<0)result.put(n.ssid,n.pass);
        return result;
    }
};
}
