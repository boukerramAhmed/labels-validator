{{/*
Expand the name of the chart.
*/}}
{{- define "label-validator.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Create a default fully qualified app name.
We truncate at 63 chars because some Kubernetes name fields are limited to this (by the DNS naming spec).
If release name contains chart name it will be used as a full name.
*/}}
{{- define "label-validator.fullname" -}}
{{- if .Values.fullnameOverride }}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- $name := default .Chart.Name .Values.nameOverride }}
{{- if contains $name .Release.Name }}
{{- .Release.Name | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- end }}
{{- end }}

{{/*
Create chart name and version as used by the chart label.
*/}}
{{- define "label-validator.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Common labels
*/}}
{{- define "label-validator.labels" -}}
helm.sh/chart: {{ include "label-validator.chart" . }}
{{ include "label-validator.selectorLabels" . }}
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}

{{/*
Selector labels
*/}}
{{- define "label-validator.selectorLabels" -}}
app.kubernetes.io/name: {{ include "label-validator.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{/*
Create the name of the service account to use
*/}}
{{- define "label-validator.serviceAccountName" -}}
{{- if .Values.serviceAccount.create }}
{{- default (include "label-validator.fullname" .) .Values.serviceAccount.name }}
{{- else }}
{{- default "default" .Values.serviceAccount.name }}
{{- end }}
{{- end }}


{{/*

*/}}
{{- define "label-validator.serviceName" -}}
{{- include "label-validator.fullname" . }}.{{ .Release.Namespace }}.svc.cluster
{{- end }}


{{/*
Volumes pour le webhook
*/}}
{{- define "label-validator.volumes" -}}
- name: {{ .Values.volumeName | default "tls-certs" }}
  secret:
    secretName: {{ .Values.tlsSecretName | default "tls" }}
{{- end }}

{{/*
VolumeMounts pour le webhook
*/}}


{{- define "label-validator.volumeMounts" -}}
- name: {{ .Values.volumeName | default "tls-certs" }}
  mountPath: {{ .Values.certPath | default "/app/certs/" }}
  readOnly: true
{{- end }}

