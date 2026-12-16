"""Request bodies of the internal API (see docs/contract.md, section 4.3)."""

from rest_framework import serializers

from dsr.models import Actor, Channel, MailType, RequestType, Status


class RequestCreateSerializer(serializers.Serializer):
    organization_slug = serializers.SlugField()
    channel = serializers.ChoiceField(choices=Channel.choices)
    external_id = serializers.CharField(max_length=255)
    thread_id = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    sender_email = serializers.EmailField()
    raw_text = serializers.CharField(required=False, allow_blank=True, default="")
    received_at = serializers.DateTimeField()


class MailSerializer(serializers.Serializer):
    mail_type = serializers.ChoiceField(choices=MailType.choices)


class ClassificationSerializer(serializers.Serializer):
    type = serializers.ChoiceField(choices=RequestType.choices)
    first_name = serializers.CharField(required=False, allow_blank=True, default="")
    last_name = serializers.CharField(required=False, allow_blank=True, default="")
    email = serializers.EmailField(required=False, allow_blank=True, default="")
    confidence = serializers.FloatField(min_value=0, max_value=1)
    third_party = serializers.BooleanField(default=False)
    injection_suspected = serializers.BooleanField(default=False)
    reason = serializers.CharField(required=False, allow_blank=True, default="")
    summary = serializers.CharField(required=False, allow_blank=True, default="")


class ConnectorResultSerializer(serializers.Serializer):
    # Free text on purpose: a new client system (e.g. Airtable) must not break n8n's calls.
    system = serializers.CharField(max_length=20)
    object = serializers.CharField(max_length=100)
    found = serializers.IntegerField(min_value=0)
    deleted = serializers.IntegerField(min_value=0)
    remaining = serializers.IntegerField(min_value=0)
    response_sha256 = serializers.CharField(max_length=64, allow_blank=True)
    error = serializers.CharField(allow_null=True, allow_blank=True, required=False, default=None)


class ResultsSerializer(serializers.Serializer):
    results = ConnectorResultSerializer(many=True)


class ProofsSerializer(ResultsSerializer):
    attempt = serializers.IntegerField(min_value=1)


class TransitionSerializer(serializers.Serializer):
    to_status = serializers.ChoiceField(choices=Status.choices)
    actor = serializers.ChoiceField(choices=Actor.choices)
    note = serializers.CharField(required=False, allow_blank=True, default="")


class ConnectorLookupSerializer(serializers.Serializer):
    request_id = serializers.IntegerField(min_value=1)
    email = serializers.EmailField()
    first_name = serializers.CharField(required=False, allow_blank=True, default="")
    last_name = serializers.CharField(required=False, allow_blank=True, default="")
