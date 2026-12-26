// Inspect the compiled Windows form without starting installation or showing a window.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Drawing;
using System.Windows.Forms;

internal static class InspectSetup {
    static void Check(bool value, string reason) { if (!value) throw new Exception(reason); }

    static void CheckActivation(Assembly setup) {
        var method=setup.GetType("Deployment",true).GetMethod("Replace", BindingFlags.NonPublic | BindingFlags.Static);
        var replace=(Action<string,string>)Delegate.CreateDelegate(typeof(Action<string,string>),method);
        string root=Path.Combine(Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location),Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(root);
        string index=Path.Combine(root,"current.txt"),staged=Path.Combine(root,"staged");
        File.WriteAllText(index,"old");
        File.WriteAllText(staged,"new");
        using (var held=new FileStream(index,FileMode.Open,FileAccess.Read,FileShare.ReadWrite)) {
            var release=new System.Threading.Thread(delegate(){System.Threading.Thread.Sleep(240);held.Dispose();});
            release.Start();
            try { replace(staged,index); } finally { release.Join(); }
        }
        Check(File.ReadAllText(index)=="new" && !File.Exists(staged),"Temporary lock interrupted activation.");
        File.WriteAllText(staged,"another");
        bool rejected=false;
        using (var held=new FileStream(index,FileMode.Open,FileAccess.Read,FileShare.ReadWrite)) {
            try { replace(staged,index); }
            catch(IOException) { rejected=true; }
        }
        Check(rejected && File.ReadAllText(index)=="new" && File.ReadAllText(staged)=="another",
            "Persistent lock damaged the current or staged version.");
        for(int i=0;i<40;i++){
            if(i!=0)File.WriteAllText(staged,i.ToString());
            replace(staged,index);
        }
        Check(File.ReadAllText(index)=="39" && Directory.GetFiles(root).Length==1,
            "Repeated switches lost the current version or left backup files.");
        Console.WriteLine("PASS temporary and sustained locks, bounded failure and 40 file replacements");
    }

    [STAThread]
    static int Main(string[] args) {
        try { Run(args); return 0; }
        catch(Exception e) {Console.Error.WriteLine(e.ToString()); return 1;}
    }
    static void Run(string[] args) {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        var setup = Assembly.LoadFrom(args[0]).GetType("Setup",true);
        bool patch = args[1] == "patch";
        if(!patch && args[2]=="1")CheckActivation(setup.Assembly);
        // A positive parent automatically starts an update in OnShown. Never supply one here.
        using (var form = (Form)Activator.CreateInstance(setup, BindingFlags.Instance | BindingFlags.NonPublic,
                null, new object[]{null,0}, null)) {
            var handle = form.Handle;
            foreach(Control child in form.Controls){ var h = child.Handle; }
            typeof(Form).GetMethod("OnLoad", BindingFlags.NonPublic | BindingFlags.Instance)
                .Invoke(form, new object[]{EventArgs.Empty});
            typeof(Form).GetMethod("OnShown", BindingFlags.NonPublic | BindingFlags.Instance)
                .Invoke(form, new object[]{EventArgs.Empty});
            form.PerformLayout();
            var controls = form.Controls.Cast<Control>().ToList();
            var install = (Button)form.AcceptButton;
            var cancel = (Button)form.CancelButton;
            var shortcut = controls.OfType<CheckBox>().Single();
            Check(!form.Visible && install.Enabled!=patch, "Unexpected setup state.");
            Check(shortcut.Checked && cancel.Text==(patch?"Close":"Cancel"),"Unexpected startup choices.");
            if (patch) Check(controls.Any(c=>c.Text.Contains("Updates")), "No patch guidance.");
            else { shortcut.Checked=false; Check(!shortcut.Checked,"Shortcut option stuck."); shortcut.Checked=true; }
            float scale=float.Parse(args[2],System.Globalization.CultureInfo.InvariantCulture);
            float dpi;
            using(var g=form.CreateGraphics()) dpi=g.DpiX;
            // Simulate an additional scale change for a geometry check only.
            Check(Math.Abs(form.ClientSize.Width-560*dpi/96)<3,"Setup did not scale at startup.");
            if(scale!=1) {
                form.Scale(new SizeF(scale,scale));
                foreach(var c in controls)c.Font=new Font(c.Font.FontFamily,c.Font.Size*scale,c.Font.Style);
            }
            using(var bitmap = new Bitmap(form.ClientSize.Width,form.ClientSize.Height)) {
                using(var graphics=Graphics.FromImage(bitmap)) {
                    graphics.Clear(form.BackColor);
                    foreach(var c in controls) {
                        if(c is ProgressBar || (patch && c==shortcut))continue;
                        using(var rendered=new Bitmap(c.Width,c.Height)) {
                            c.DrawToBitmap(rendered,new Rectangle(0,0,c.Width,c.Height));
                            graphics.DrawImageUnscaled(rendered,c.Location);
                        }
                    }
                }
                bitmap.Save(args[3],System.Drawing.Imaging.ImageFormat.Png);
            }
            Console.WriteLine("Setup {0}, {1} dpi, factor {2}, client {3}",args[1],dpi,scale,form.ClientSize);
            foreach(var c in controls){
                if(c is ProgressBar || (patch && c==shortcut))continue;
                foreach (var next in controls) {
                    if (next==c || next is ProgressBar || (patch && next==shortcut))continue;
                    Check(!next.Bounds.IntersectsWith(c.Bounds),"Overlap: "+c.Text+" / "+next.Text+" "+c.Bounds+" "+next.Bounds);
                }
                Check(form.ClientRectangle.Contains(c.Bounds), "Control outside setup window: "+c.Text);
                if(c is Button || c is CheckBox) {
                    var text=c==install && !patch?"Open Starlemetry":c.Text;
                    var buttonSize=TextRenderer.MeasureText(text,c.Font);
                    Check(buttonSize.Width+(c==shortcut?36:10)<=c.Width && buttonSize.Height<=c.Height,"Button clipped: "+text);
                }
                if(c is Label){
                    var size=TextRenderer.MeasureText(c.Text,c.Font,new Size(c.Width,9999),TextFormatFlags.WordBreak);
                    Check(size.Height<=c.Height && size.Width<=c.Width,"Label clipped: "+c.Text);
                }
            }
            // Check only Cancel / Close. The installer action is deliberately never invoked.
            typeof(Button).GetMethod("OnClick",BindingFlags.NonPublic|BindingFlags.Instance)
                .Invoke(cancel,new object[]{EventArgs.Empty});
            Check(form.IsDisposed,"Cancel did not close the dialog.");
        }
    }
}
