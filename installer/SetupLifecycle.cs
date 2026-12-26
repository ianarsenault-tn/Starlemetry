// Test assembly only. The production sources use aliases for these platform
// boundaries. Windows still creates real shortcuts in a temporary directory.
using System;
using System.IO;
using System.Collections.Generic;
using System.Diagnostics;
using System.Reflection;
using System.Windows.Forms;
using System.Threading;

namespace Rehearsal {
    static class Environment {
        internal enum SpecialFolder { LocalApplicationData, Programs, DesktopDirectory }
        internal static string GetFolderPath(SpecialFolder folder) {
            string path=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,folder.ToString());
            Directory.CreateDirectory(path);
            return path;
        }
    }
    static class Registry {
        internal static readonly Store CurrentUser=new Store();
        internal sealed class Store : IDisposable {
            internal readonly Dictionary<string,object> values=new Dictionary<string,object>();
            internal Store CreateSubKey(string key) {
                Deployment.Require(key==Deployment.Uninstall,"Wrong uninstall key");
                return this;
            }
            internal void SetValue(string name,object value,params object[] options) { values[name]=value; }
            internal void DeleteSubKey(string key,bool strict) {
                Deployment.Require(key==Deployment.Uninstall,"Wrong uninstall key");
                values.Clear();
            }
            public void Dispose(){}
        }
    }
    static class Process {
        internal static string target;
        internal static System.Diagnostics.Process[] GetProcessesByName(string name) {
            return new System.Diagnostics.Process[0];
        }
        internal static System.Diagnostics.Process GetProcessById(int pid) {
            // The simulated parent has already closed.
            Deployment.Require(pid==1234,"Unexpected update parent");
            throw new ArgumentException();
        }
        internal static void Start(ProcessStartInfo info) {
            Deployment.Require(File.Exists(info.FileName) && info.WorkingDirectory==Path.GetDirectoryName(info.FileName),
                "Invalid launch directory");
            target=info.FileName;
        }
        internal static void Start(string copy,string args) {
            Deployment.Require(args=="--remove" && File.Exists(copy) &&
                Path.GetDirectoryName(copy)==Path.GetDirectoryName(Application.ExecutablePath),"Wrong helper");
            target=copy;
        }
    }
    static class MessageBox {
        internal static bool allow;
        internal static DialogResult Show(string text,string title,MessageBoxButtons buttons,MessageBoxIcon icon,
            MessageBoxDefaultButton initial=MessageBoxDefaultButton.Button1) {
            Deployment.Require(buttons==MessageBoxButtons.YesNo && initial==MessageBoxDefaultButton.Button2,text);
            return allow ? DialogResult.Yes : DialogResult.No;
        }
    }
    static class Assembly {
        internal static System.Reflection.Assembly package;
        internal static System.Reflection.Assembly GetExecutingAssembly(){ return package; }
    }
    static class Build {
        internal static string Release,StarterDigest;
        internal static bool Patch;
        internal static void Read(string file) {
            Assembly.package=System.Reflection.Assembly.LoadFile(file);
            var type=Assembly.package.GetType("Build",true);
            Release=(string)type.GetField("Release").GetValue(null);
            StarterDigest=(string)type.GetField("StarterDigest").GetValue(null);
            Patch=(bool)type.GetField("Patch").GetValue(null);
        }
    }

    static class Lifecycle {
        static readonly string root=Deployment.Root;
        static readonly string exe=Path.Combine(root,Deployment.Entry);
        static string Active() {return Deployment.Folder(root,Deployment.Versions(root)[0]);}
        static void Check(bool value,string reason) { Deployment.Require(value,reason); }
        static void Click(Button button) {
            typeof(Button).GetMethod("OnClick",BindingFlags.NonPublic|BindingFlags.Instance)
                .Invoke(button,new object[]{EventArgs.Empty});
        }
        static void Install(string file,string original) {
            Build.Read(file);
            bool update=original!=null;
            Check(Build.Patch==update,"Wrong installer");
            Process.target=null;
            using (var form=(Form)Activator.CreateInstance(typeof(Setup),BindingFlags.NonPublic|BindingFlags.Instance,
                    null,new object[]{original,update?1234:0},null)) {
                var handle=form.Handle;
                var button=(Button)form.AcceptButton;
                typeof(Form).GetMethod("OnShown",BindingFlags.NonPublic|BindingFlags.Instance)
                    .Invoke(form,new object[]{EventArgs.Empty});
                if(!update)Click(button);
                var clock=Stopwatch.StartNew();
                while(!button.Enabled && clock.Elapsed.TotalSeconds<55) {
                    Application.DoEvents();
                    Thread.Sleep(10);
                }
                Check(button.Text=="Open Starlemetry","Setup did not finish: "+button.Text);
                if(!update)Click(button);
                Check(Process.target==Path.Combine(Active(),Deployment.App),"Launch selected the wrong build");
                var registration=Registry.CurrentUser.values;
                Check((string)registration["UninstallString"]=="\""+exe+"\" --uninstall" &&
                    (string)registration["DisplayVersion"]==Build.Release &&
                    (string)registration["InstallLocation"]==root,"Incorrect registration");
            }
        }
        static void Launch(params string[] args) {
            int result=(int)typeof(Launcher).GetMethod("Main",BindingFlags.NonPublic|BindingFlags.Static)
                .Invoke(null,new object[]{args});
            Check(result==0,"Launcher failed");
        }
        static void CheckLink(string path,string args) {
            Check(File.Exists(path),"Missing shortcut");
            dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
            dynamic link=shell.CreateShortcut(path);
            Check(String.Equals((string)link.TargetPath,exe,StringComparison.OrdinalIgnoreCase) &&
                (string)link.Arguments==args,"Shortcut target mismatch");
        }
        [STAThread] static int Main(string[] args) {
            try {
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                string sandbox=AppDomain.CurrentDomain.BaseDirectory;
                Check(Path.GetFullPath(Path.GetTempPath())==sandbox && root.StartsWith(sandbox) &&
                    Deployment.Menu.StartsWith(sandbox) && Deployment.Shortcut.StartsWith(sandbox) &&
                    !Directory.Exists(root),"Expected a disposable installation");
                string saved=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"saved.txt");
                File.WriteAllText(saved,"keep");
                string ticket=Guid.NewGuid().ToString("N");
                Check(!SetupTicket.ConfirmLaunch(ticket),"Expired handoff accepted");
                string name=@"Local\Starlemetry.Update."+ticket;
                using(var ready=new EventWaitHandle(false,EventResetMode.ManualReset,name+".ready"))
                using(var go=new EventWaitHandle(false,EventResetMode.ManualReset,name+".go")){
                    var waiting=System.Threading.Tasks.Task.Run(()=>SetupTicket.ConfirmLaunch(ticket));
                    Check(ready.WaitOne(3000)&&!waiting.IsCompleted,"Setup started before permission");
                    go.Set();
                    Check(waiting.Result,"Setup did not accept a live handoff");
                }
                Console.WriteLine("PASS setup needs a live update ticket before applying changes");
                Check(Setup.ManagedSource(root)==null,"An unmanaged folder cannot provide models");
                Install(args[0],null);
                Check(Setup.ManagedSource(root)==Active(),"Manual recovery did not find the installed model source");
                Build.Read(args[1]);
                using(var manual=(Form)Activator.CreateInstance(typeof(Setup),BindingFlags.NonPublic|BindingFlags.Instance,
                        null,new object[]{Setup.ManagedSource(root),0},null)){
                    var handle=manual.Handle;
                    var current=Active();
                    typeof(Form).GetMethod("OnShown",BindingFlags.NonPublic|BindingFlags.Instance)
                        .Invoke(manual,new object[]{EventArgs.Empty});
                    var install=(Button)manual.AcceptButton;
                    Check(install.Enabled&&install.Text=="Install"&&Active()==current,"Manual recovery must wait for a click");
                }
                string first=Active();
                CheckLink(Path.Combine(Deployment.Menu,"Starlemetry.lnk"),"");
                CheckLink(Path.Combine(Deployment.Menu,"Previous version.lnk"),"--rollback");
                CheckLink(Deployment.Shortcut,"");
                Console.WriteLine("PASS offscreen Install and Open, Start menu and desktop links, registration fields");
                Install(args[1],first);
                string second=Active();
                Check(first!=second && Deployment.Versions(root).Length==2,"No previous installation");
                CheckLink(Deployment.Shortcut,"");
                Process.target=null;
                Launch();
                Check(Process.target==Path.Combine(second,Deployment.App),"Wrong restart target");
                Launch("--rollback");
                Check(Active()==second,"Cancel switched the installed build");
                MessageBox.allow=true;
                Launch("--rollback");
                Check(Active()==first && Process.target==Path.Combine(first,Deployment.App),"Rollback failed");
                Console.WriteLine("PASS patch handoff, restart target, rollback cancellation and approval");
                Launch("--uninstall");
                Check(Path.GetFileName(Process.target).StartsWith("Starlemetry-remove-"),"Missing removal helper");
                MessageBox.allow=false;
                Launch("--remove");
                Check(Active()==first && File.Exists(exe),"Removal ignored cancel");
                MessageBox.allow=true;
                Launch("--remove");
                Check(!Directory.Exists(root) && !Directory.Exists(Deployment.Menu) &&
                    !File.Exists(Deployment.Shortcut) && Registry.CurrentUser.values.Count==0 &&
                    File.ReadAllText(saved)=="keep","Unexpected state after removal");
                Console.WriteLine("PASS uninstall cancellation, approved cleanup and saved data preservation");
                return 0;
            }catch(Exception error){Console.Error.WriteLine(error);return 1;}
        }
    }
}
