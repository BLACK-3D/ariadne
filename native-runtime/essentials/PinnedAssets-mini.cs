using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
namespace AriadneDesktop{
 internal static class PinnedAssets{
  internal const string BookName="wikipedia_en-simple_all_mini_2026-09";
  internal const string ArchiveFile="wikipedia_en-simple_all_mini_2026-09.zim";
  internal const string ArchiveHash="a6a56861f8dedca2e2434d921c61c74e552c80310623173b1ec31e80ce1a692e";
  internal const string Edition="abbreviated text, no pictures";
  internal const string ModelFile="qwen25-15b-q4.gguf";
  internal const string ModelHash="6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e";
  internal static readonly Dictionary<string,string> Cpu=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase){
            {"ggml-base.dll","da344ac2eae00a8d35f41444d4f02c99c6840b8c22ed739d77d2cddf3cdcba34"},
            {"ggml-cpu-alderlake.dll","bc355e16d12999217ee0e0146c47a17b6b02e02a4d0709795bf55e9da182209e"},
            {"ggml-cpu-cannonlake.dll","2407e77cd9283c9f41457df4de875dbebf8a5ba29942df72e8475336551cfca9"},
            {"ggml-cpu-cascadelake.dll","9eee40b47a01eae33a9820851dabc3cd433afb70d3fb074a354906ca16191a9e"},
            {"ggml-cpu-cooperlake.dll","42ec179768153c0a3d4b5b627dc842b08e643512b684cd62cb84c4caafc3f480"},
            {"ggml-cpu-haswell.dll","331c3a98349d3e9fcd9e9957fe1c34a5eb60d5437ce64b8413689cbeb5467735"},
            {"ggml-cpu-icelake.dll","8950c66c38de5a753ed017587f33f59e2ee353df19285af857b299f654cc0f26"},
            {"ggml-cpu-ivybridge.dll","7b006f491c437462119feee09f7b7367f1f17f703c59dbe78f9f84e4213b6cb2"},
            {"ggml-cpu-piledriver.dll","769b6fc716ca478673feb704bf8b4f705fe5b8d051fc42df35efec6cf968e173"},
            {"ggml-cpu-sandybridge.dll","34e4b752a7d7b767943dde321dfc2bcb791781a4d0f143b95614de1d72f4c036"},
            {"ggml-cpu-sapphirerapids.dll","4b39cfa57c5b6cedd0e23d13f5e5b2fdd6e6c7a5576529b7804ee3504bc3ed4c"},
            {"ggml-cpu-skylakex.dll","e5fd2ac9ae3b92e533b0a8a98476651f970b42703b5df0bfa3bc79c25bf2a419"},
            {"ggml-cpu-sse42.dll","dcde5b0b47c85ff713a02d198d257b89e35440718f708fcfd800abb6dcce5846"},
            {"ggml-cpu-x64.dll","1150c0ada8d63ea04ac9700768e236b965cb1d0ca2ab4b7b58a00846dddcee4a"},
            {"ggml-cpu-zen4.dll","a4e1f87a09a353cb16a0906555ed2932a6322696c8372682c069993972975a3b"},
            {"ggml-rpc.dll","f0ca44b5ac1ee611189d3d5d749b188940b7bba306a2f5e81748edf9098698ee"},
            {"ggml.dll","c1e3b51152d0e0a0cd484828ad6217edbd996b49199f0ba9b0e0fc7ea8c1cc93"},
            {"libomp.dll","1e4222f195d84e7355109d778e751dfe3c085e42c947f7fe3d7853181329dd40"},
            {"LICENSE-LLVM-OpenMP","fdad1758a9e1f9d5a81e18879b3406772115edc92c24bfa36b70c654f325e8e4"},
            {"llama-common.dll","5a58495c2a711a1ff33c4c4a2f99f1509410d69ec8656dfd72440f92f7b394dd"},
            {"llama-server-impl.dll","1f7183446d8cc88e2534f4b8ce69ce8b0996b0f3097376c2851e41183bb18c03"},
            {"llama-server.exe","df427eb8d227080ba986955f11f9dbde563602c333cd010e44e85a88d77d220a"},
            {"llama.dll","7b978aff73995a1f09a2415fe55d808943259053114f2ce27fcb12bbbfea992d"},
            {"mtmd.dll","2bede7e83fd7393078c974e41aaa8bd477c22f7481137fa4162072466ad6233a"}
  };
  internal static readonly Dictionary<string,string> Kiwix=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase){
            {"icudt74.dll","ce6f56b89f3c7163a166210977642559c87033b579ff129c61443de57fbd771b"},
            {"icuin74.dll","a80efbe7966ecd99a86b9f1694bad6995c8b43febc1b42fbff5a3f5e9a6e36ff"},
            {"icuio74.dll","febda93002c9e70a2dee1da316a799b5416a6ec5430fa88aa9af82bba3ada0a6"},
            {"icutu74.dll","e533bd62973d215f5306b24c2bd473cc3b161c7f88819812284ee18132ca9560"},
            {"icuuc74.dll","0e3ec2d0d821b6244b78129334aed0e7ebe3cde51f00d2ff77170c4900af7f67"},
            {"kiwix-serve.exe","58d961f8d0e772edd88a6c894a6b82fc1051d87a6791633e22bae47084ad2335"}
  };
  internal static readonly Dictionary<string,string> Manuals=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase){
            {"FEMA-Are-You-Ready.pdf","3873f8ae7528389adacab72259c37b9ae3c507bd3ae23783122e06586560040c"},
            {"FEMA-Hazard-Sheets.pdf","079108e88643fcc37bbcb4e46ce4aa1336b0f59acb4847c271c0ce930f0c79c2"},
            {"NIST-Metric-Card.pdf","714dfe298c99241a5872fcb15af958815af7c6b34be705c24b3dc1e2813c057f"},
            {"USGS-Water-Cycle.pdf","4913ba12d08b0bce88e9d1a0d801a6e77458dd8d4bb85317e72929cee2550613"},
            {"FEMA-Winter-Storm.pdf","a0acd6a6889718d67d514018462c57574091a851535b6630ec4c2de9336d709f"},
            {"FEMA-Caregiver-Guide.pdf","859e338e1465663782a0d550f6e6e13b5c6af8200d7b4e700d4b8eb537bc1c36"}
  };
  internal static void VerifyFile(string file,string hash){
   if(!File.Exists(file))throw new FileNotFoundException("Required local file missing",Path.GetFileName(file));
   using(var f=File.OpenRead(file))using(var sha=SHA256.Create()){
    string actual=BitConverter.ToString(sha.ComputeHash(f)).Replace("-","");
    if(!String.Equals(actual,hash,StringComparison.OrdinalIgnoreCase))throw new InvalidOperationException("Integrity check failed: "+Path.GetFileName(file));
   }
  }
  static void VerifySet(string dir,Dictionary<string,string> dict){
   if(!Directory.Exists(dir))throw new DirectoryNotFoundException("Required local runtime missing.");
   foreach(var f in Directory.GetFiles(dir))if((f.EndsWith(".dll",StringComparison.OrdinalIgnoreCase)||f.EndsWith(".exe",StringComparison.OrdinalIgnoreCase))&&!dict.ContainsKey(Path.GetFileName(f)))throw new InvalidOperationException("Unexpected runtime executable or DLL");
   foreach(var kv in dict)VerifyFile(Path.Combine(dir,kv.Key),kv.Value);
  }
  internal static void VerifyCpu(string root){VerifySet(Path.Combine(root,"cpu"),Cpu);}
  internal static void VerifyKiwix(string root){VerifySet(Path.Combine(root,"kiwix"),Kiwix);}
 }
}