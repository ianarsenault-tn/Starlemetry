using System;
using System.IO;
using System.Diagnostics;
using System.Windows.Forms;
using Microsoft.Win32;
using System.Reflection;
using System.Linq;
using System.Threading;

internal static class Launcher {
    [STAThread] static int Main(string[] args){
        Application.EnableVisualStyles();
        try{
            var root=Deployment.Root;
            var installed=Path.Combine(root,Deployment.Entry);
            Deployment.Require(File.Exists(installed),"Run Starlemetry Setup to install the application.");
            Deployment.Prepare(root);
            if(args.Length==0){Deployment.Launch(root);return 0;}
            if(args[0]=="--uninstall"){
                var copy=Path.Combine(Path.GetTempPath(),"Starlemetry-remove-"+Guid.NewGuid().ToString("N")+".exe");
                File.Copy(installed,copy);
                Process.Start(copy,"--remove");return 0;
            }
            using(var access=new FileStream(Deployment.SafePath(root,"maintenance.lock"),FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None,1,FileOptions.DeleteOnClose)){
                Deployment.Require(!Deployment.Busy(root),"Exit Starlemetry before changing your installation.");
                if(args[0]=="--rollback"){
                    Deployment.Require(Deployment.Versions(root).Length==2,"There is no previous version on this PC.");
                    if(!Confirm("Switch back to the previous build? Your personal files will stay in place. Older versions may not show newer features."))return 0;
                    Deployment.Rollback(root);
                    string app=Path.Combine(Deployment.Folder(root,Deployment.Versions(root)[0]),Deployment.App);
                    Deployment.Register(root,FileVersionInfo.GetVersionInfo(app).ProductVersion.Split('+')[0],false);
                    Deployment.Launch(root);
                }else if(args[0]=="--remove"){
                    if(!Confirm("Uninstall Starlemetry for this Windows user? Saved devices, preferences, layouts and recordings will stay on this PC."))return 0;
                    foreach(string id in Deployment.Versions(root))Deployment.RemoveBuild(root,id);
                    Deployment.Link(Deployment.Shortcut,installed,"",true);
                    foreach(var name in new[]{"Starlemetry.lnk","Previous version.lnk"})
                        Deployment.Link(Path.Combine(Deployment.Menu,name),installed,"",true);
                    if(Directory.Exists(Deployment.Menu)&&!Directory.EnumerateFileSystemEntries(Deployment.Menu).Any())Directory.Delete(Deployment.Menu);
                    File.Delete(Deployment.SafePath(root,"current.txt"));
                    File.Delete(installed);
                    Registry.CurrentUser.DeleteSubKey(Deployment.Uninstall,false);
                    if(Directory.EnumerateFileSystemEntries(root).All(path=>
                        Path.GetFileName(path)=="maintenance.lock"||Path.GetFileName(path)=="owner.txt"))
                        File.Delete(Deployment.SafePath(root,"owner.txt"));
                }
            }
            if(!Directory.EnumerateFileSystemEntries(root).Any())Directory.Delete(root);
            return 0;
        }catch(Exception e){
            MessageBox.Show(e.Message,"Starlemetry",MessageBoxButtons.OK,MessageBoxIcon.Warning);return 1;
        }
    }
    static bool Confirm(string text){
        return MessageBox.Show(text,"Starlemetry",MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)==DialogResult.Yes;
    }
}
