{{- .Page.Store.Set "tdOutputFormat" "markdown" -}}
{{- $text := partial "content/markdown-document.md" . -}}
{{- partial "book/legacy-file.html" (dict "page" . "output" (.OutputFormats.Get "markdown") "text" $text) -}}
{{ $text -}}
