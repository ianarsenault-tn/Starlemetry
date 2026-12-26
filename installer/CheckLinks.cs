// Compiled only by checks/installation.py. Work entirely in an isolated test folder.
using System;
using System.IO;
using System.Reflection;

internal static class CheckLinks {
    [STAThread] static void Main() {
        string temp = Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location);
        string target = Path.Combine(temp, "Starlemetry-install-check", Deployment.Entry);
        Deployment.Require(File.Exists(target), "Expected the staged launcher.");
        string dir = Path.Combine(temp, "Shortcut check " + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        foreach (string argument in new[] {"", "--rollback"}) {
            string file = Path.Combine(dir, argument == "" ? "Starlemetry.lnk" : "Previous version.lnk");
            Deployment.Link(file, target, argument, false);
            dynamic read = shell.CreateShortcut(file);
            Deployment.Require(String.Equals((string)read.TargetPath, target, StringComparison.OrdinalIgnoreCase)
                && String.Equals((string)read.WorkingDirectory, Path.GetDirectoryName(target), StringComparison.OrdinalIgnoreCase)
                && (string)read.Arguments == argument, "Shortcut did not point to the installed launcher.");
            // A shortcut pointing to another application must survive both install and uninstall.
            string other = Assembly.GetExecutingAssembly().Location;
            Deployment.Link(file, other, "", false);
            Deployment.Link(file, other, "", true);
            Deployment.Require(File.Exists(file) &&
                String.Equals((string)shell.CreateShortcut(file).TargetPath, target, StringComparison.OrdinalIgnoreCase),
                "Another application's link changed.");
            Deployment.Link(file, target, argument, true);
            Deployment.Require(!File.Exists(file), "Managed shortcut was left behind.");
        }
    }
}
