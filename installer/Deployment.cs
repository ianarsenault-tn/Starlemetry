// Windows setup and launcher share the same directory and activation rules.
// Only the application files live here. A Windows user's profile is separate.
using System;
using System.IO;
using System.Text;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using System.Reflection;
using System.Diagnostics;
using System.Linq;
using Microsoft.Win32;

internal static class Deployment {
    internal const string Marker="Starlemetry managed installation v1";
    internal const string App="Starlemetry.exe";
    internal const string Entry="Start Starlemetry.exe";
    internal const string Uninstall=@"Software\Microsoft\Windows\CurrentVersion\Uninstall\Starlemetry";
    internal static string Root {
        get {return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Programs","Starlemetry");}
    }
    internal static readonly Encoding Utf8=new UTF8Encoding(false,true);
    internal static string Hex(byte[] bytes) {return BitConverter.ToString(bytes).Replace("-","").ToLowerInvariant();}
    internal static string Digest(Stream stream) {using(var sha=SHA256.Create())return Hex(sha.ComputeHash(stream));}
    internal static void Require(bool ok,string reason) {
        if(!ok)throw new InvalidDataException(reason);
    }
    internal static void NoLink(string path) {
        if(Directory.Exists(path)||File.Exists(path))
            Require((File.GetAttributes(path)&FileAttributes.ReparsePoint)==0,"A setup folder contains a redirected path.");
    }
    internal static string SafePath(string root,string relative) {
        var path=Path.GetFullPath(root);
        NoLink(path);
        foreach(var part in relative.Split('/')){
            Require(part.Length>0 && !part.EndsWith(".") && !part.EndsWith(" ") &&
                part.IndexOfAny(Path.GetInvalidFileNameChars())<0 && part.IndexOf('\\')<0,
                "Unexpected package path.");
            path=Path.Combine(path,part);
            NoLink(path);
        }
        return path;
    }
    internal static string Folder(string root,string id) {
        Require(Regex.IsMatch(id,@"\Aapp-[0-9a-f]{32}\z"),"Installation identifier is invalid.");
        return SafePath(root,id);
    }
    internal static void Prepare(string root) {
        Directory.CreateDirectory(root);
        NoLink(root);
        var path=SafePath(root,"owner.txt");
        if(!File.Exists(path)){
            Require(!Directory.EnumerateFileSystemEntries(root).Any(),"The destination is already in use. Move that folder before installing.");
            File.WriteAllText(path,Marker,Utf8);
        }
        Require(File.ReadAllText(path,Utf8)==Marker,"Unexpected installation folder.");
    }
    internal static string[] Versions(string root) {
        var path=SafePath(root,"current.txt");
        if(!File.Exists(path))return new string[0];
        var ids=File.ReadAllLines(path,Utf8);
        Require(ids.Length>0 && ids.Length<=2,"Installation index is invalid.");
        foreach(var id in ids)Folder(root,id);
        return ids;
    }
    internal static void Replace(string source,string target) {
        NoLink(source);NoLink(target);
        if(!File.Exists(target)){File.Move(source,target);return;}
        // Keep the old file recoverable if Windows fails partway through ReplaceFile.
        var backup=SafePath(Path.GetDirectoryName(target),Guid.NewGuid().ToString("N")+".previous");
        for(int attempt=0;;attempt++){
            NoLink(source);NoLink(target);NoLink(backup);
            try{
                File.Replace(source,target,backup);
                break;
            }catch(IOException error){
                if(File.Exists(backup)){
                    if(!File.Exists(target)){NoLink(backup);File.Move(backup,target);}
                    throw;
                }
                // A short sharing/lock conflict or ERROR_UNABLE_TO_REMOVE_REPLACED
                // can leave both originals intact. Only retry this local file operation.
                int code=error.HResult & 0xffff;
                if(attempt>=5 || (code!=32 && code!=33 && code!=1175) ||
                   !File.Exists(source) || !File.Exists(target))throw;
                System.Threading.Thread.Sleep(50 << attempt);
            }
        }
        // The new index may already be active. A cleanup failure must not undo activation.
        try{File.Delete(backup);}catch(IOException){}catch(UnauthorizedAccessException){}
    }
    internal static void Activate(string root,string id,string previous) {
        Require(File.Exists(SafePath(Folder(root,id),App)),"Missing launcher.");
        if(previous!=null)Folder(root,previous);
        var temp=SafePath(root,Guid.NewGuid().ToString("N")+".next");
        try{
            File.WriteAllLines(temp,previous==null?new[]{id}:new[]{id,previous},Utf8);
            Replace(temp,SafePath(root,"current.txt"));
        }finally{File.Delete(temp);}
    }
    // Each file is enumerated explicitly. Leave unrelated files and edits alone.
    internal static void RemoveBuild(string root,string id) {
        var folder=Folder(root,id);
        var inventory=SafePath(folder,"package.sha256");
        if(!File.Exists(inventory))return;
        var dirs=new HashSet<string>();
        var files=new List<string>();
        foreach(string row in File.ReadAllLines(inventory,Utf8)){
            Require(row.Length>66 && row.Substring(64,2)=="  ","Invalid installation inventory.");
            var file=SafePath(folder,row.Substring(66));
            if(File.Exists(file)){
                using(var f=File.OpenRead(file))if(Digest(f)!=row.Substring(0,64))continue;
                files.Add(file);
            }
            for(string p=Path.GetDirectoryName(file);p!=folder;p=Path.GetDirectoryName(p))dirs.Add(p);
        }
        foreach(var file in files)File.Delete(file);
        foreach(var dir in dirs.OrderByDescending(p=>p.Length))
            if(Directory.Exists(dir)&&!Directory.EnumerateFileSystemEntries(dir).Any())Directory.Delete(dir);
        File.Delete(inventory);
        if(!Directory.EnumerateFileSystemEntries(folder).Any())Directory.Delete(folder);
    }
    internal static void Launch(string root) {
        string[] ids=Versions(root);
        Require(ids.Length>0,"Install Starlemetry before launching.");
        var path=SafePath(Folder(root,ids[0]),App);
        Process.Start(new ProcessStartInfo(path){WorkingDirectory=Path.GetDirectoryName(path),UseShellExecute=true});
    }
    internal static void Rollback(string root) {
        var ids=Versions(root);
        Require(ids.Length==2,"No previous version is available.");
        Activate(root,ids[1],ids[0]);
    }
    internal static bool Busy(string root) {
        foreach(var p in Process.GetProcessesByName("Starlemetry")){
            using(p){
                try{
                    if(p.MainModule.FileName.StartsWith(root+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))return true;
                }catch(InvalidOperationException){}catch(System.ComponentModel.Win32Exception){}
            }
        }
        return false;
    }
    internal static string Menu {get{return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs),"Starlemetry");}}
    internal static string Shortcut {get{return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory),"Starlemetry.lnk");}}
    internal static void Link(string path,string exe,string args,bool remove){
        dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        dynamic link=shell.CreateShortcut(path);
        if(File.Exists(path)&&!String.Equals(link.TargetPath,exe,StringComparison.OrdinalIgnoreCase))return;
        if(remove){File.Delete(path);return;}
        link.TargetPath=exe;link.Arguments=args;link.WorkingDirectory=Path.GetDirectoryName(exe);link.IconLocation=exe+",0";
        link.Save();
    }
    internal static void Register(string root,string version,bool desktop) {
        var exe=SafePath(root,Entry);
        Directory.CreateDirectory(Menu);
        Link(Path.Combine(Menu,"Starlemetry.lnk"),exe,"",false);
        Link(Path.Combine(Menu,"Previous version.lnk"),exe,"--rollback",false);
        if(desktop)Link(Shortcut,exe,"",false);
        using(var key=Registry.CurrentUser.CreateSubKey(Uninstall)){
            key.SetValue("DisplayName","Starlemetry");key.SetValue("DisplayVersion",version);
            key.SetValue("DisplayIcon",exe);key.SetValue("Publisher","Starlemetry");
            key.SetValue("InstallLocation",root);key.SetValue("UninstallString","\""+exe+"\" --uninstall");
            key.SetValue("NoModify",1,RegistryValueKind.DWord);key.SetValue("NoRepair",1,RegistryValueKind.DWord);
        }
    }
}
