using System;
using System.IO;
using System.IO.Compression;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;

internal static class Package {
    static Stream Resource(string name){
        var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream(name);
        if(stream==null)throw new InvalidDataException("Setup is incomplete. Download it again from starlemetry.com.");
        return stream;
    }
    static string[] Inventory(){
        using(var text=new StreamReader(Resource("package.sha256"),Deployment.Utf8))
            return text.ReadToEnd().Split(new[]{'\r','\n'},StringSplitOptions.RemoveEmptyEntries);
    }
    static void Check(string path,string hash) {
        using(var file=File.OpenRead(path))Deployment.Require(Deployment.Digest(file)==hash,
            "File verification failed. Download the full installer from starlemetry.com.");
    }
    internal static string Install(string root,string source,bool desktop,bool isolated,Action<int,string> progress) {
        Deployment.Prepare(root);
        using(var access=new FileStream(Deployment.SafePath(root,"maintenance.lock"),FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None,1,FileOptions.DeleteOnClose)){
            var ids=Deployment.Versions(root);
            if(!isolated)Deployment.Require(!Deployment.Busy(root),"Exit Starlemetry and retry setup.");
            var id="app-"+Guid.NewGuid().ToString("N");
            var folder=Deployment.Folder(root,id);
            var index=Inventory();
            var seen=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            var stub=Deployment.SafePath(root,id+".next");
            bool activated=false;
            Directory.CreateDirectory(folder);
            File.WriteAllLines(Deployment.SafePath(folder,"package.sha256"),index,Deployment.Utf8);
            try{
                using(var stream=Resource("payload.zip"))
                using(var zip=new ZipArchive(stream,ZipArchiveMode.Read)){
                    int count=0,loaded=0;
                    foreach(var row in index){
                        Deployment.Require(row.Length>66 && row.Substring(64,2)=="  ","Invalid setup inventory.");
                        var name=row.Substring(66);
                        Deployment.Require(seen.Add(name),"Duplicate setup entry.");
                        string path=Deployment.SafePath(folder,name);
                        Directory.CreateDirectory(Path.GetDirectoryName(path));
                        var entry=zip.GetEntry("Starlemetry/"+name);
                        bool model=name.StartsWith("Resources/Models/",StringComparison.Ordinal);
                        progress(3+count++*89/index.Length,model?"Verifying 3D models":"Installing flight instruments");
                        if(entry!=null){
                            using(var input=entry.Open())
                            using(var output=new FileStream(path,FileMode.CreateNew))input.CopyTo(output);
                            loaded++;
                        }else{
                            Deployment.Require(Build.Patch&&model&&source!=null,"Setup is incomplete. Use the full installer.");
                            var original=Deployment.SafePath(source,name);
                            Deployment.Require(File.Exists(original),"A model is missing. Use the full installer.");
                            File.Copy(original,path);
                        }
                        try{Check(path,row.Substring(0,64));}
                        catch{File.Delete(path);throw;}
                    }
                    Deployment.Require(loaded==zip.Entries.Count && seen.Contains(Deployment.App) &&
                        seen.Contains("Resources/Starlemetry.html") && seen.Contains("START HERE.html"),"Incomplete setup package.");
                }
                progress(94,"Preparing the Start menu");
                using(var input=Resource("starter.exe"))
                using(var output=new FileStream(stub,FileMode.CreateNew))input.CopyTo(output);
                Check(stub,Build.StarterDigest);
                Deployment.Replace(stub,Deployment.SafePath(root,Deployment.Entry));
                if(!isolated)Deployment.Register(root,Build.Release,desktop);
                Deployment.Activate(root,id,ids.FirstOrDefault());
                activated=true;
                if(ids.Length==2){
                    progress(98,"Retaining the previous build");
                    try{Deployment.RemoveBuild(root,ids[1]);}
                    catch(IOException){}catch(UnauthorizedAccessException){}
                }
                progress(100,"Ready to fly");
                return folder;
            }finally{
                if(!activated){
                    try{Deployment.RemoveBuild(root,id);}catch(IOException){}catch(UnauthorizedAccessException){}
                }
                File.Delete(stub);
            }
        }
    }
}
