        // Stage coefficients once in internal SRAM for this block of 480.
        // Four independent accumulators per tile. Preserve the order of
        // every addition within each result, with FP contraction disabled.
        alignas(16) float local[taps];
        std::memcpy(local,coeff,sizeof local);
        for(int i=0;i<480;i+=4){
            float a=0,b=0,c=0,d=0;
            const float *x=history+i;
            float x0=x[0],x1=x[1],x2=x[2];
            for(int j=0;j<taps;j+=4){
                float x3=x[j+3],x4=x[j+4],x5=x[j+5],x6=x[j+6];
                const float *k=local+j;
                a+=x0*k[0]; b+=x1*k[0]; c+=x2*k[0]; d+=x3*k[0];
                a+=x1*k[1]; b+=x2*k[1]; c+=x3*k[1]; d+=x4*k[1];
                a+=x2*k[2]; b+=x3*k[2]; c+=x4*k[2]; d+=x5*k[2];
                a+=x3*k[3]; b+=x4*k[3]; c+=x5*k[3]; d+=x6*k[3];
                x0=x4; x1=x5; x2=x6;
            }
            const float echo[]={a,b,c,d};
            for(int j=0;j<4;j++){
                const int t=i+j;
                const float mic=pending[t%delay];
                pending[t%delay]=pcm[2*t];
                s.data[t]={s.window[t]*(mic-echo[j]),s.window[t]*echo[j]};
            }
        }
