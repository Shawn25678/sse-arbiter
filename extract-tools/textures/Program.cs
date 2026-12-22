// Reads full-size textures out of PoE 2's streamed index. Opens the game's files for reading only.
// textures <Bundles2> <out folder> <path.dds>...
using System.Text;
var root=args[0];var outDir=args[1];Directory.CreateDirectory(outDir);
byte[] Open(string file,int at=0,int size=-1){using var s=new FileStream(file,FileMode.Open,FileAccess.Read,FileShare.ReadWrite);using var b=new LibBundle3.Bundle(s,true,null);return size<0?b.ReadWithoutCache().ToArray():b.ReadWithoutCache(at,size).ToArray();}
static ulong Hash(byte[] k){const ulong m=0xc6a4a7935bd1e995;ulong h=0x1337B33FUL^((ulong)k.Length*m);int i=0;for(;i+8<=k.Length;i+=8){ulong x=BitConverter.ToUInt64(k,i);x*=m;x^=x>>47;x*=m;h^=x;h*=m;}
 if(i<k.Length){ulong t=0;for(int j=k.Length-1;j>=i;j--)t=t<<8|k[j];h^=t;h*=m;}h^=h>>47;h*=m;h^=h>>47;return h;}
var left=args.Skip(2).Select(x=>x.ToLowerInvariant()).ToDictionary(x=>Hash(Encoding.UTF8.GetBytes(x)));
foreach(var name in new[]{"_.index.high.bin","_.index.low.bin"}){
 if(left.Count==0)break;var r=new BinaryReader(new MemoryStream(Open(Path.Combine(root,name))));
 var bundles=new string[r.ReadInt32()];for(int i=0;i<bundles.Length;i++){bundles[i]=Encoding.UTF8.GetString(r.ReadBytes(r.ReadInt32()));r.ReadInt32();}
 int n=r.ReadInt32();Console.WriteLine($"{name}: {bundles.Length} bundles, {n} files");
 for(int i=0;i<n;i++){ulong h=r.ReadUInt64();int b=r.ReadInt32(),at=r.ReadInt32(),size=r.ReadInt32();if(!left.TryGetValue(h,out var p))continue;
  var f=Path.Combine(root,bundles[b]+".bundle.bin");if(!File.Exists(f)){Console.WriteLine("not installed: "+p);continue;}
  File.WriteAllBytes(Path.Combine(outDir,Path.GetFileName(p)),Open(f,at,size));Console.WriteLine($"{size,10} {p}");left.Remove(h);}
}
foreach(var p in left.Values)Console.WriteLine("missing: "+p);
