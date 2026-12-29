import java.util.*; import java.util.concurrent.*;
public class Lab {
  static final int T=10;
  static void par(Runnable r) throws Exception {
    var es=Executors.newFixedThreadPool(T); var go=new CountDownLatch(1); var fs=new ArrayList<Future<?>>();
    for(int i=0;i<T;i++) fs.add(es.submit(()->{go.await(); r.run(); return null;}));
    go.countDown(); for(var f:fs) f.get(); es.shutdown();
  }
  static double bench(Map<Integer,Integer> m) throws Exception {
    long s=System.nanoTime();
    par(()->{ for(int j=0;j<200_000;j++){int v=ThreadLocalRandom.current().nextInt(); m.put(v,v); m.get(v);} });
    return (System.nanoTime()-s)/1e6;
  }
  public static void main(String[] a) throws Exception {
    for(int k=0;k<5;k++){
      Map<String,Integer> h=new HashMap<>(); String hs;
      try{ par(()->{for(int j=0;j<10000;j++) h.put(""+j,j);}); hs=""+h.size(); }catch(ExecutionException e){hs="exception "+e.getCause();}
      var c=new ConcurrentHashMap<String,Integer>(); par(()->{for(int j=0;j<10000;j++) c.put(""+j,j);});
      System.out.println("size HashMap="+hs+" CHM="+c.size());
    }
    for(int k=0;k<5;k++){
      var bad=new ConcurrentHashMap<String,Integer>(Map.of("view",0)); par(()->{for(int j=0;j<10000;j++) bad.put("view",bad.get("view")+1);});
      var good=new ConcurrentHashMap<String,Integer>(); par(()->{for(int j=0;j<10000;j++) good.merge("view",1,Integer::sum);});
      System.out.println("counter get+put="+bad.get("view")+" merge="+good.get("view"));
    }
    for(int k=0;k<8;k++){ System.gc(); double x=bench(new Hashtable<>()); System.gc(); double y=bench(Collections.synchronizedMap(new HashMap<>())); System.gc(); double z=bench(new ConcurrentHashMap<>());
      System.out.printf("%s ms Hashtable=%.0f syncMap=%.0f CHM=%.0f%n",k<3?"warmup":"run",x,y,z);}
  }
}
