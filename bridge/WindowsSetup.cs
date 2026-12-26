using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;

// Only the local dashboard can start setup. Keep all Windows attachment checks
// and the original download intact, including when opening its folder.
static class WindowsSetup {
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetWindowTextW(IntPtr hwnd,StringBuilder text,int limit);

    // The bridge is a GUI process with no window of its own. Associate shell UI
    // with our active dashboard only. Never take ownership of a game window.
    static IntPtr Owner(){
        if(!OperatingSystem.IsWindows())return IntPtr.Zero;
        var hwnd=GetForegroundWindow();
        var prefix="Starlemetry "+Program.AppVersion+" · Flight companion";
        var title=new StringBuilder(prefix.Length+1);
        return hwnd!=IntPtr.Zero && GetWindowTextW(hwnd,title,title.Capacity)==prefix.Length &&
            title.ToString()==prefix ? hwnd : IntPtr.Zero;
    }

    internal static Task<Process> Start(string path,string ticket,CancellationToken token){
        var start=new ProcessStartInfo(path){
            UseShellExecute=true,ErrorDialog=true,WindowStyle=ProcessWindowStyle.Normal,
            WorkingDirectory=Path.GetDirectoryName(path)!
        };
        start.ArgumentList.Add("--update");
        start.ArgumentList.Add(Path.TrimEndingDirectorySeparator(AppContext.BaseDirectory));
        start.ArgumentList.Add(Environment.ProcessId.ToString());
        start.ArgumentList.Add(ticket);

        // ShellExecute can wait in native code for a user decision. Keep the
        // thread pool free for status, cancellation and device traffic.
        var result=new TaskCompletionSource<Process>(TaskCreationOptions.RunContinuationsAsynchronously);
        var thread=new Thread(()=>{
            try{
                start.ErrorDialogParentHandle=Owner();
                token.ThrowIfCancellationRequested();
                result.TrySetResult(Process.Start(start)??throw new IOException());
            }catch(Exception e){result.TrySetException(e);}
        }) {IsBackground=true,Name="Starlemetry Windows setup"};
        if(OperatingSystem.IsWindows())thread.SetApartmentState(ApartmentState.STA);
        thread.Start();
        return result.Task;
    }

    internal static void Reveal(string path){
        var explorer=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Windows),"explorer.exe");
        var info=new ProcessStartInfo(explorer){UseShellExecute=true,Arguments="/select,\""+path+"\""};
        using var folder=Process.Start(info);
    }
}
