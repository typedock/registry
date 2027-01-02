// Copied into the pinned TypeDock checkout by CI. Only signs temporary test data.
package registry

import (
	"encoding/json"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"github.com/typedock/typedock/internal/component"
	"github.com/typedock/typedock/internal/content"
	"github.com/typedock/typedock/internal/core"
	"github.com/typedock/typedock/internal/db"
	"github.com/typedock/typedock/internal/plugin"
	"github.com/typedock/typedock/internal/theme"
	"github.com/typedock/typedock/internal/update"
)

func TestRegistryDistribution(t *testing.T) {
	root := os.Getenv("REGISTRY_DIST")
	raw, err := os.ReadFile(filepath.Join(root, "v2/catalog.json"))
	if err != nil { t.Fatal(err) }
	priv, pub, err := update.GenerateHybridKeyPair()
	if err != nil { t.Fatal(err) }
	sig, err := update.SignHybridWithContext(priv, update.RegistryCatalogSignatureContext, raw, "preview", "registry CI")
	if err != nil { t.Fatal(err) }
	mux := http.NewServeMux()
	mux.HandleFunc("/v2/catalog.json.sig", func(w http.ResponseWriter, r *http.Request) {
		_, _ = w.Write([]byte(sig))
	})
	mux.Handle("/", http.FileServer(http.Dir(root)))
	srv := httptest.NewTLSServer(mux)
	defer srv.Close()
	cfg := core.DefaultConfig(t.TempDir())
	if err := cfg.EnsureDirs(); err != nil { t.Fatal(err) }
	database, err := db.Open(cfg)
	if err != nil { t.Fatal(err) }
	defer database.Close()
	if _, err := database.Migrate(); err != nil { t.Fatal(err) }
	site := content.NewSiteService(database)
	mgr := plugin.NewManager(cfg, database, site, nil, nil, nil, nil, component.NewRegistry(), slog.Default())
	client := &Client{BaseURL: srv.URL + "/v2", HTTPClient: srv.Client(), Site: site, TrustedKeys: []string{pub.FormatPublicKey()}}
	verified, err := client.FetchLatestCatalog(t.Context())
	if err != nil { t.Fatal(err) }
	for _, p := range verified.Catalog.Plugins {
		for i := range p.Releases {
			if _, err := client.DownloadReleaseZip(t.Context(), p.Slug, &p.Releases[i]); err != nil { t.Fatal(err) }
		}
	}
	// The pinned client verifies the whole catalog but exposes only plugins.
	var catalog struct {
		Themes []struct {
			Slug string
			Releases []struct {
				Version string
				Path string `json:"download_path"`
			}
		}
	}
	if err := json.Unmarshal(raw, &catalog); err != nil { t.Fatal(err) }
	for _, item := range catalog.Themes {
		for _, rel := range item.Releases {
			t.Run(item.Slug+"@"+rel.Version, func(t *testing.T) {
				dir := t.TempDir()
				if err := os.CopyFS(filepath.Join(dir, "default"), os.DirFS("../../themes/default")); err != nil { t.Fatal(err) }
				loader := theme.NewLoader(dir, site, component.NewSlotService(database))
				data, err := os.ReadFile(filepath.Join(root, "v2", rel.Path))
				if err != nil { t.Fatal(err) }
				for _, replace := range []bool{false, true} {
					man, _, err := loader.InstallZip(data, item.Slug, replace, "registry-ci")
					if err != nil { t.Fatal(err) }
					if man.Slug != item.Slug || man.Version != rel.Version { t.Fatal("theme identity mismatch") }
				}
			})
		}
	}
	if entry, found := verified.Catalog.PluginBySlug("last-updated"); found && len(entry.Releases) == 0 && len(entry.Revoked) > 0 { t.Skip("Plugin withdrawn") }
	items := verified.Catalog.Search("最終更新日", "ja")
	if len(items) != 1 || items[0].Slug != "last-updated" { t.Fatal("Japanese search failed") }
	p := items[0]
	rel, ok := p.LatestCompatibleRelease("0.9.0")
	if !ok {
		if len(p.Revoked) > 0 { t.Skip("Plugin withdrawn") }
		t.Fatal("No compatible release")
	}
	_, _, _, err = InstallPlugin(t.Context(), client, mgr, InstallOptions{
		Slug: p.Slug, Version: rel.Version, ExpectedSHA256: rel.SHA256,
		ExpectedDisclosuresHash: p.EffectiveDisclosures(rel).Digest(),
	})
	if err != nil { t.Fatal(err) }
	if mgr.IsEnabled(p.Slug) { t.Fatal("Installation must leave plugin disabled") }
	if err := mgr.Enable(p.Slug); err != nil { t.Fatal(err) }
	renderer := component.NewRenderer(mgr.Components, nil, nil)
	rc := &component.RenderContext{Post: &content.Post{ID:"demo", Slug:"demo", PostType:"post", UpdatedAt:"2026-12-29T03:00:00Z"}}
	html, err := renderer.Render("last_updated", map[string]any{"label":"<label>"}, rc)
	if err != nil || !strings.Contains(html, "2026-12-29") || strings.Contains(html, "<label>") { t.Fatalf("HTML %q %v", html, err) }
	md, err := renderer.RenderMarkdown("last_updated", nil, rc)
	if err != nil || !strings.Contains(md, "2026-12-29") { t.Fatalf("Markdown %q %v", md, err) }
}
