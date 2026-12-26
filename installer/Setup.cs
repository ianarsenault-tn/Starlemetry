using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Windows.Forms;

internal sealed class Setup : Form {
    readonly Label message=new Label(), heading=new Label();
    readonly Button install=new Button(), later=new Button();
    readonly ProgressBar progress=new ProgressBar();
    readonly CheckBox shortcut=new CheckBox();
    readonly string source;
    readonly int parent;
    bool busy,done;
    static readonly Color ice=Color.FromArgb(60,224,255),ink=Color.FromArgb(5,18,32);
    static readonly Color muted=Color.FromArgb(180,208,226);
    [STAThread]
    static int Main(string[] args) {
        string source=args.Length>=2?args[1]:null;
        if(args.Length>0&&(args[0]=="--verify-only"||args[0]=="--verify-rollback")){
            // Exercise the real package and activation logic without shell integration.
            // This path cannot launch any payload or modify the user's installation.
            try{
                string root=Path.Combine(Path.GetTempPath(),"Starlemetry-install-check");
                if(args[0]=="--verify-rollback"){
                    Deployment.Prepare(root);
                    Deployment.Rollback(root);
                }else Package.Install(root,source,false,true,delegate{});
                return 0;
            }catch(Exception e){Console.Error.WriteLine(e.Message);return 1;}
        }
        int pid=0;
        string ticket=null;
        if(args.Length>0&&args[0]=="--update"){
            if((args.Length!=3&&args.Length!=4)||!int.TryParse(args[2],out pid)||pid<=0)return 1;
            if(args.Length==4)ticket=args[3];
        }else source=Build.Patch?ManagedSource(Deployment.Root):null;

        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        using(var window=new Setup(source,pid)){
            // Create the real window before telling the running dashboard it can
            // shut down. Never start installation on a stale/canceled ticket.
            if(ticket!=null&&(window.Handle==IntPtr.Zero||!SetupTicket.ConfirmLaunch(ticket)))return 1;
            Application.Run(window);
        }
        return 0;
    }

    // Opening a patch from Explorer always requires an explicit Install click.
    // Only reuse the current managed installation. Package.Install verifies
    // every copied model against the new package before switching versions.
    internal static string ManagedSource(string root){
        try{
            var marker=Deployment.SafePath(root,"owner.txt");
            if(!File.Exists(marker)||File.ReadAllText(marker,Deployment.Utf8)!=Deployment.Marker)return null;
            var current=Deployment.Versions(root).FirstOrDefault();
            if(current==null)return null;
            var folder=Deployment.Folder(root,current);
            return File.Exists(Deployment.SafePath(folder,Deployment.App))?folder:null;
        }catch(IOException){return null;}
        catch(InvalidDataException){return null;}
        catch(UnauthorizedAccessException){return null;}
    }
    Setup(string from,int pid) {
        SuspendLayout();
        source=from;parent=pid;
        Text="Starlemetry "+Build.Release+" • Setup";
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        StartPosition=FormStartPosition.CenterScreen;FormBorderStyle=FormBorderStyle.FixedDialog;
        MaximizeBox=false;BackColor=ink;ForeColor=Color.White;
        ClientSize=new Size(560,340);
        Font=new Font("Segoe UI",11);
        var mark=new PictureBox{Image=Icon.ToBitmap(),SizeMode=PictureBoxSizeMode.Zoom};
        Add(mark,30,26,36,36);
        var brand=new Label{Text="S T A R L E M E T R Y   /   "+Build.Release,
            ForeColor=ice,Font=new Font("Consolas",11,FontStyle.Bold)};
        Add(brand,75,35,435,28);
        heading.Font=new Font("Segoe UI",20,FontStyle.Bold);
        heading.Text=Build.Patch||parent>0?"Update Starlemetry":"Install Starlemetry";
        Add(heading,27,76,504,51);
        message.ForeColor=muted;
        message.Text="Install for your Windows account and open Starlemetry from Start. Your pairings, settings and flights stay on this PC.";
        Add(message,31,135,493,73);
        shortcut.Text="Add a desktop shortcut";shortcut.Checked=parent==0;
        Add(shortcut,32,211,460,32);
        Add(progress,32,224,496,8);progress.Visible=false;
        Style(later,Color.FromArgb(16,43,64),Color.White);
        Style(install,ice,ink);
        later.Text="Cancel";later.Click+=delegate{Close();};
        install.Text="Install";install.Click+=async delegate{
            if(done){Launch();return;}
            await RunSetup();
        };
        Add(later,184,266,120,46);Add(install,316,266,212,46);
        AcceptButton=install;CancelButton=later;
        // Set the design DPI after every control is in place, before the first layout.
        AutoScaleDimensions=new SizeF(96,96);
        AutoScaleMode=AutoScaleMode.Dpi;
        ResumeLayout(true);
        FormClosing+=delegate(object o,FormClosingEventArgs e){if(busy)e.Cancel=true;};
        Shown+=async delegate{
            if(Build.Patch&&source==null){
                install.Enabled=false;
                message.Text="Open Flight settings and choose Updates to use a patch. For a new installation, download the full setup file.";
                shortcut.Visible=false;later.Text="Close";
            }else if(parent>0)await RunSetup();
            else if(Build.Patch){
                shortcut.Visible=false;shortcut.Checked=false;
                message.Text="Exit Starlemetry, then choose Install to reuse your installed models. Your settings and flights stay on this PC.";
            }
        };
    }
    void Add(Control c,int x,int y,int w,int h){c.SetBounds(x,y,w,h);Controls.Add(c);}
    void Style(Button b,Color fill,Color text){
        b.FlatStyle=FlatStyle.Flat;b.FlatAppearance.BorderSize=0;b.BackColor=fill;b.ForeColor=text;
        b.Font=new Font("Segoe UI",11,FontStyle.Bold);b.Cursor=Cursors.Hand;
    }
    void Launch(){
        try{Deployment.Launch(Deployment.Root);Close();}
        catch(Exception){message.Text="Could not open Starlemetry. Try the shortcut in the Start menu.";later.Text="Close";}
    }
    async Task RunSetup(){
        if(busy)return;
        busy=true;later.Enabled=install.Enabled=false;shortcut.Visible=false;progress.Visible=true;
        heading.Text=parent>0?"Updating Starlemetry":"Installing Starlemetry";
        message.Text=parent>0?"Waiting for Starlemetry to close…":"Preparing files…";
        bool desktop=shortcut.Checked;
        try{
            await Task.Run(delegate{
                if(parent>0){
                    try{using(var p=Process.GetProcessById(parent)){
                        Deployment.Require(p.WaitForExit(60000),"Exit Starlemetry before updating.");
                    }}catch(ArgumentException){}
                }
                int last=-1;
                Package.Install(Deployment.Root,source,desktop,false,delegate(int pct,string text){
                    if(pct==last)return;
                    last=pct;
                    BeginInvoke(new Action(delegate{progress.Value=pct;message.Text=text+"…";}));
                });
            });
            done=true;heading.Text="Ready to fly";progress.Visible=false;
            install.Text="Open Starlemetry";later.Text="Close";
            message.Text="Open Starlemetry now or from the Start menu. Your settings and saved flights stay on this PC.";
        }catch(Exception error){
            heading.Text="Setup paused";progress.Visible=false;install.Text="Retry";
            message.Text=error is InvalidDataException?error.Message:
                "Check free disk space, close Starlemetry and retry. Your saved data stays on this PC.";
        }finally{busy=false;install.Enabled=later.Enabled=true;}
        if(done&&parent>0)Launch();
    }
}
