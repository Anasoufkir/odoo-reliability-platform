{{- define "erp.fullname" -}}
{{- printf "%s" .Release.Name | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "erp.labels" -}}
app.kubernetes.io/name: erp
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Values.image.tag | quote }}
app.kubernetes.io/part-of: odoo-reliability-platform
app.kubernetes.io/managed-by: {{ .Release.Service }}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version }}
{{- end -}}

{{- define "erp.selectorLabels" -}}
app.kubernetes.io/name: erp
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/component: odoo
{{- end -}}

{{- define "erp.dbSelectorLabels" -}}
app.kubernetes.io/name: erp
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/component: postgresql
{{- end -}}

{{- define "erp.image" -}}
{{ printf "%s:%s" .Values.image.repository .Values.image.tag }}
{{- end -}}
