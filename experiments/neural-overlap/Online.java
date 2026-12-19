import java.io.*;
import java.nio.*;
/** Same frozen model, persistent sessions. Each request specifies the
 * number of whole 8 ms hops available at this tick, 0 clears history. */
public final class Online {
    public static void main(String[] args)throws Exception{
        var in=new DataInputStream(new BufferedInputStream(System.in));
        var out=new BufferedOutputStream(System.out);
        byte[] source=new byte[1024],dest=new byte[512];
        var src=ByteBuffer.wrap(source).order(ByteOrder.LITTLE_ENDIAN).asFloatBuffer();
        var result=ByteBuffer.wrap(dest).order(ByteOrder.LITTLE_ENDIAN).asFloatBuffer();
        try(var a=new DuplexAec(args[0])){
            for(int count;(count=in.read())!=-1;){
                if(count==0){a.reset();continue;}
                if(count>4)throw new IOException("invalid hop count");
                for(int i=0;i<count;i++){
                    in.readFully(source);
                    a.step(src.rewind(),result.rewind());
                    out.write(dest);
                }
                out.flush();
            }
        }
    }
}
