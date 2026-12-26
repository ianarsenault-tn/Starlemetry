using System.Security.Cryptography;
using System.Text.Json;
using Microsoft.AspNetCore.DataProtection;

// Identity is the local certificate or the private WebRTC rendezvous key.
// Never serialize a game passphrase, session token or live control ticket.
sealed record TouchPairing(string Address, string Adapter, string Mask, int Port,
    string Verifier, byte[] Identity, bool Controls, bool Paused = false, bool Web = false);

sealed partial class DisplayStore
{
    private string DeviceFile => Path.Combine(directory,"touch-device.bin");
    private IDataProtector? pairingProtector;
    private IDataProtector PairingProtector => pairingProtector ??= DataProtectionProvider.Create(
        new DirectoryInfo(Path.Combine(directory,"touch-keys")), config => {
            if(!OperatingSystem.IsWindows())throw new PlatformNotSupportedException();
            config.SetApplicationName("Starlemetry.Touch").ProtectKeysWithDpapi();
        }).CreateProtector("remembered-display.v1");

    public bool HasDevice => File.Exists(DeviceFile);
    public TouchPairing? ReadDevice(){
        lock(gate) {
            if(!HasDevice)return null;
            return JsonSerializer.Deserialize<TouchPairing>(PairingProtector.Unprotect(File.ReadAllBytes(DeviceFile)))
                ?? throw new JsonException();
        }
    }
    public void SaveDevice(TouchPairing? device){
        lock(gate){
            if(device==null){if(HasDevice)File.Delete(DeviceFile);return;}
            Directory.CreateDirectory(directory);
            var bytes=PairingProtector.Protect(JsonSerializer.SerializeToUtf8Bytes(device));
            var temp=Path.Combine(directory,Path.GetRandomFileName());
            try {
                File.WriteAllBytes(temp,bytes);
                File.Move(temp,DeviceFile,true);
            } finally {File.Delete(temp);}
        }
    }
    public static bool PairingError(Exception e) => e is IOException or UnauthorizedAccessException
        or CryptographicException or InvalidOperationException or JsonException or PlatformNotSupportedException;
}
