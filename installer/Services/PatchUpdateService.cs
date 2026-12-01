using System.Net.Http;
using System.Security.Cryptography;
using System.Text.Json;

namespace RobRunTurkceYama.Services;

/// <summary>
/// Uzak yama paketi (TR bundle) güncellemesi.
/// 130 MB EXE'yi yeniden indirmeden sadece çeviri metinlerini tazeler:
/// https://robrunturkceyama.com/patch.json + ~150 KB bundle.
/// Hata / çevrimdışı durumunda sessizce EXE'ye gömülü pakete döner.
/// </summary>
public static class PatchUpdateService
{
    public const string ManifestUrl = "https://robrunturkceyama.com/patch.json";

    public const string BundleFileName = PatchService.TrBundleFileName;

    private const long MinBundleBytes = 10_000;
    private const long MaxBundleBytes = 32L * 1024 * 1024;

    private static readonly HttpClient Http = new()
    {
        Timeout = TimeSpan.FromSeconds(12)
    };

    private static readonly JsonSerializerOptions JsonOpts = new()
    {
        PropertyNameCaseInsensitive = true
    };

    public sealed class RemotePatch
    {
        public string Version { get; set; } = "";
        public string BundleUrl { get; set; } = "";
        public string Sha256 { get; set; } = "";
        public string Notes { get; set; } = "";
    }

    private sealed class AppliedState
    {
        public string Version { get; set; } = "";
        public string Sha256 { get; set; } = "";
    }

    public static string StateDir => Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
        "RobRunTurkceYama",
        "PatchState");

    public static string CachedBundlePath => Path.Combine(StateDir, BundleFileName);

    /// <summary>Aktif uzak paketin SHA-256'sı; null ise gömülü paket kullanılıyor.</summary>
    public static string? ActiveSha256 { get; private set; }

    /// <summary>
    /// Yeni çeviri paketi varsa indirir ve kuruluma hazırlar.
    /// Dönen değer: aktif paketin SHA-256'sı, gömülü paket kullanılacaksa null.
    /// </summary>
    public static async Task<string?> SyncAsync()
    {
        ActiveSha256 = null;
        try
        {
            var remote = await FetchAsync().ConfigureAwait(false);
            if (remote is null)
            {
                return null;
            }

            var sha = remote.Sha256.Trim().ToUpperInvariant();
            if (string.IsNullOrWhiteSpace(remote.Version) || !IsHexSha256(sha))
            {
                return null;
            }

            var applied = ReadState();
            if (applied is not null &&
                applied.Version.Trim().Equals(remote.Version.Trim(), StringComparison.OrdinalIgnoreCase) &&
                applied.Sha256.Trim().Equals(sha, StringComparison.OrdinalIgnoreCase) &&
                File.Exists(CachedBundlePath) &&
                Sha256File(CachedBundlePath).Equals(sha, StringComparison.OrdinalIgnoreCase))
            {
                Activate(sha);
                return sha;
            }

            if (await DownloadAsync(remote, sha).ConfigureAwait(false) is null)
            {
                return null;
            }

            Activate(sha);
            WriteState(new AppliedState { Version = remote.Version.Trim(), Sha256 = sha });
            return sha;
        }
        catch
        {
            // Çevrimdışı / site yok / indirme hatası: gömülü paketle devam
            ActiveSha256 = null;
            return null;
        }
    }

    private static async Task<RemotePatch?> FetchAsync()
    {
        using var resp = await Http.GetAsync(ManifestUrl).ConfigureAwait(false);
        if (!resp.IsSuccessStatusCode)
        {
            return null;
        }

        await using var stream = await resp.Content.ReadAsStreamAsync().ConfigureAwait(false);
        var info = await JsonSerializer
            .DeserializeAsync<RemotePatch>(stream, JsonOpts)
            .ConfigureAwait(false);

        if (info is null || string.IsNullOrWhiteSpace(info.BundleUrl))
        {
            return null;
        }

        if (!Uri.TryCreate(info.BundleUrl, UriKind.Absolute, out var uri) ||
            uri.Scheme != Uri.UriSchemeHttps)
        {
            return null;
        }

        return info;
    }

    private static async Task<string?> DownloadAsync(RemotePatch remote, string sha)
    {
        using var resp = await Http
            .GetAsync(remote.BundleUrl, HttpCompletionOption.ResponseHeadersRead)
            .ConfigureAwait(false);
        if (!resp.IsSuccessStatusCode)
        {
            return null;
        }

        var declared = resp.Content.Headers.ContentLength;
        if (declared is > 0 && (declared < MinBundleBytes || declared > MaxBundleBytes))
        {
            return null;
        }

        Directory.CreateDirectory(StateDir);
        var tmp = CachedBundlePath + ".download";
        try
        {
            await using (var file = new FileStream(
                             tmp,
                             FileMode.Create,
                             FileAccess.Write,
                             FileShare.None,
                             81920,
                             useAsync: true))
            {
                await resp.Content.CopyToAsync(file).ConfigureAwait(false);
            }

            var info = new FileInfo(tmp);
            if (info.Length < MinBundleBytes || info.Length > MaxBundleBytes)
            {
                return null;
            }

            // SHA-256 eşleşmezse bozuk/yanlış paket: gömülü paket kullanılır
            if (!Sha256File(tmp).Equals(sha, StringComparison.OrdinalIgnoreCase))
            {
                return null;
            }

            File.Move(tmp, CachedBundlePath, overwrite: true);
            return CachedBundlePath;
        }
        finally
        {
            TryDelete(tmp);
        }
    }

    /// <summary>Worker'ın göreceği PatchData klasörlerine indirilen paketi bırakır.</summary>
    private static void Activate(string sha)
    {
        ActiveSha256 = sha;
        if (!File.Exists(CachedBundlePath))
        {
            return;
        }

        foreach (var dir in new[]
                 {
                     Path.Combine(AppContext.BaseDirectory, "PatchData"),
                     Path.Combine(
                         Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                         "RobRunTurkceYama",
                         "PatchData")
                 })
        {
            try
            {
                Directory.CreateDirectory(dir);
                var dest = Path.Combine(dir, BundleFileName);
                if (File.Exists(dest) &&
                    Sha256File(dest).Equals(sha, StringComparison.OrdinalIgnoreCase))
                {
                    continue;
                }

                File.Copy(CachedBundlePath, dest, overwrite: true);
            }
            catch
            {
                // Klasör yazılamıyorsa diğer aday denenir
            }
        }
    }

    private static AppliedState? ReadState()
    {
        try
        {
            var path = Path.Combine(StateDir, "applied.json");
            if (!File.Exists(path))
            {
                return null;
            }

            return JsonSerializer.Deserialize<AppliedState>(File.ReadAllText(path), JsonOpts);
        }
        catch
        {
            return null;
        }
    }

    private static void WriteState(AppliedState state)
    {
        try
        {
            Directory.CreateDirectory(StateDir);
            File.WriteAllText(
                Path.Combine(StateDir, "applied.json"),
                JsonSerializer.Serialize(state, JsonOpts));
        }
        catch
        {
            // ignore
        }
    }

    private static bool IsHexSha256(string value) =>
        value.Length == 64 && value.All(c => Uri.IsHexDigit(c));

    private static string Sha256File(string path)
    {
        using var stream = File.OpenRead(path);
        return Convert.ToHexString(SHA256.HashData(stream));
    }

    private static void TryDelete(string path)
    {
        try
        {
            if (File.Exists(path))
            {
                File.Delete(path);
            }
        }
        catch
        {
            // ignore
        }
    }
}
