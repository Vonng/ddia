{{- .Page.Store.Set "tdOutputFormat" "markdown" -}}
{{- $body := partial "content/markdown-links.html" (dict "page" . "body" .RawContent) -}}
{{- $text := printf "# %s" (strings.TrimSpace .Title) -}}
{{- with strings.TrimSpace .Description }}{{ $text = printf "%s\n\n> %s" $text (replace . "\n" "\n> ") }}{{ end -}}
{{- $text = printf "%s\n\n%s" $text $body -}}
{{- partial "book/legacy-file.html" (dict "page" . "output" (.OutputFormats.Get "markdown") "text" $text) -}}
{{ $text -}}
