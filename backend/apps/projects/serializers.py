from rest_framework import serializers
from .models import Project, Environment, ProjectMember
from apps.users.serializers import UserSerializer


class EnvironmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Environment
        fields = ['id', 'project', 'name', 'base_url', 'variables', 'description']
        read_only_fields = ['id', 'project']


class ProjectMemberSerializer(serializers.ModelSerializer):
    user_detail = UserSerializer(source='user', read_only=True)

    class Meta:
        model = ProjectMember
        fields = ['id', 'project', 'user', 'user_detail', 'role', 'joined_at']
        read_only_fields = ['id', 'project', 'joined_at']


class ProjectSerializer(serializers.ModelSerializer):
    owner_detail = UserSerializer(source='owner', read_only=True)
    members_detail = ProjectMemberSerializer(
        source='project_members', many=True, read_only=True
    )
    environments_detail = EnvironmentSerializer(
        source='environments', many=True, read_only=True
    )

    class Meta:
        model = Project
        fields = [
            'id', 'name', 'description', 'owner', 'owner_detail',
            'status', 'created_at', 'updated_at',
            'members_detail', 'environments_detail',
        ]
        read_only_fields = ['id', 'owner', 'created_at', 'updated_at']


class ProjectListSerializer(serializers.ModelSerializer):
    owner_detail = UserSerializer(source='owner', read_only=True)
    member_count = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = [
            'id', 'name', 'description', 'owner', 'owner_detail',
            'status', 'member_count', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'owner', 'created_at', 'updated_at']

    def get_member_count(self, obj):
        return obj.project_members.count()
