import java.io.*;
import java.nio.*;
import java.util.Arrays;
import org.bytedeco.tensorflowlite.*;
import org.bytedeco.javacpp.FloatPointer;
import static org.bytedeco.tensorflowlite.global.tensorflowlite.*;

/** Host worker. An input record is 128 microphone floats followed by 128
 * loudspeaker floats, 16 kHz, little endian. EOF ends a stream. The
 * worker never sees clean speech, labels, or future frames. */
public final class DuplexAec implements AutoCloseable {
    static final int N=512,H=128;
    static final class Part implements AutoCloseable {
        final TfLiteModel model;
        final TfLiteInterpreter engine;
        final FloatPointer[] inputs=new FloatPointer[3],outputs=new FloatPointer[2];
        final float[] state;
        Part(String path,int size){
            model=TfLiteModelCreateFromFile(path);
            if(model==null||model.isNull())throw new IllegalArgumentException(path);
            var options=TfLiteInterpreterOptionsCreate();
            TfLiteInterpreterOptionsSetNumThreads(options,1);
            engine=TfLiteInterpreterCreate(model,options);
            TfLiteInterpreterOptionsDelete(options);
            if(engine==null||engine.isNull()||TfLiteInterpreterAllocateTensors(engine)!=0)throw new IllegalStateException("allocation");
            state=new float[Math.toIntExact(TfLiteTensorByteSize(TfLiteInterpreterGetInputTensor(engine,1))/4)];
            for(int i=0;i<3;i++)inputs[i]=tensor(TfLiteInterpreterGetInputTensor(engine,i),i==1?state.length:size);
            for(int i=0;i<2;i++)outputs[i]=tensor(TfLiteInterpreterGetOutputTensor(engine,i),i==1?state.length:size);
        }
        FloatPointer tensor(TfLiteTensor t,int n){
            if(TfLiteTensorByteSize(t)!=4L*n||TfLiteTensorType(t)!=kTfLiteFloat32)throw new IllegalStateException("tensor dimensions");
            return new FloatPointer(TfLiteTensorData(t)).capacity(n);
        }
        void step(float[] mic,float[] ref,float[] dest){
            inputs[0].put(mic); inputs[1].put(state); inputs[2].put(ref);
            if(TfLiteInterpreterInvoke(engine)!=0)throw new IllegalStateException("inference");
            outputs[0].get(dest); outputs[1].get(state);
        }
        public void close(){TfLiteInterpreterDelete(engine);TfLiteModelDelete(model);}
    }
    final Part mag,phase;
    final float[] mic=new float[N],ref=new float[N],ola=new float[N],magnitude=new float[257],
        other=new float[257],mask=new float[257],estimate=new float[N],decoded=new float[N];
    final double[] re=new double[N],im=new double[N],r2=new double[N],i2=new double[N],
        co=new double[N/2],si=new double[N/2];
    DuplexAec(String dir){
        mag=new Part(dir+"/model1.tflite",257);
        phase=new Part(dir+"/model2.tflite",N);
        for(int i=0;i<N/2;i++){co[i]=Math.cos(2*Math.PI*i/N);si[i]=Math.sin(2*Math.PI*i/N);}
    }
    void fft(double[] a,double[] b,boolean inverse){
        for(int i=1,j=0;i<N;i++){
            int k=N/2;
            while((j&k)!=0){j^=k;k>>=1;}
            j|=k;
            if(i<j){double tmp=a[i];a[i]=a[j];a[j]=tmp;tmp=b[i];b[i]=b[j];b[j]=tmp;}
        }
        for(int n=1;n<N;n*=2)for(int start=0;start<N;start+=2*n)
            for(int j=0;j<n;j++){
                int k=j*(N/(2*n)),p=start+j,q=p+n;
                double x=co[k],y=inverse?si[k]:-si[k];
                double u=x*a[q]-y*b[q],v=x*b[q]+y*a[q];
                a[q]=a[p]-u;b[q]=b[p]-v;a[p]+=u;b[p]+=v;
            }
        if(inverse)for(int j=0;j<N;j++){a[j]/=N;b[j]/=N;}
    }
    void spectrum(float[] x,double[] r,double[] i,float[] dest){
        for(int k=0;k<N;k++){r[k]=x[k];i[k]=0;}
        fft(r,i,false);
        for(int k=0;k<=N/2;k++)dest[k]=(float)Math.sqrt(r[k]*r[k]+i[k]*i[k]);
    }
    void step(FloatBuffer input,FloatBuffer output){
        System.arraycopy(mic,H,mic,0,N-H);
        System.arraycopy(ref,H,ref,0,N-H);
        input.get(mic,N-H,H);input.get(ref,N-H,H);
        spectrum(mic,re,im,magnitude);spectrum(ref,r2,i2,other);
        mag.step(magnitude,other,mask);
        for(int i=0;i<N;i++){
            float v=mask[Math.min(i,N-i)];
            re[i]*=v; im[i]*=v;
        }
        fft(re,im,true);
        for(int i=0;i<N;i++)estimate[i]=(float)re[i];
        phase.step(estimate,ref,decoded);
        System.arraycopy(ola,H,ola,0,N-H);
        Arrays.fill(ola,N-H,N,0f);
        for(int i=0;i<N;i++)ola[i]+=decoded[i];
        output.put(ola,0,H);
    }
    void reset(){
        for(float[] a:new float[][]{mic,ref,ola,mag.state,phase.state})Arrays.fill(a,0);
    }
    public void close(){mag.close();phase.close();}
    public static void main(String[] args)throws Exception{
        try(var a=new DuplexAec(args[0])){
            byte[] x=new byte[H*8],y=new byte[H*4];
            var src=ByteBuffer.wrap(x).order(ByteOrder.LITTLE_ENDIAN).asFloatBuffer();
            var out=ByteBuffer.wrap(y).order(ByteOrder.LITTLE_ENDIAN).asFloatBuffer();
            var in=new DataInputStream(new BufferedInputStream(System.in));
            var sink=new BufferedOutputStream(System.out);
            // Each session consists of a signed big-endian block count
            // and exactly that many fixed records. 0 closes the worker.
            System.err.println("READY");
            for(int count;(count=in.readInt())>0;){
                a.reset();
                for(int n=0;n<count;n++){
                    in.readFully(x);
                    a.step(src.rewind(),out.rewind());
                    sink.write(y);
                    if(count==1||n%4==3)sink.flush();
                }
                sink.flush();
            }
        }
    }
}
