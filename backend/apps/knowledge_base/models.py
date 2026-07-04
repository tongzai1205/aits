from django.db import models


class KnowledgeDocument(models.Model):
    DOC_TYPE_CHOICES = (
        ('api_doc', 'API文档'),
        ('requirement', '需求文档'),
        ('design', '设计文档'),
        ('other', '其他'),
    )

    project = models.ForeignKey(
        'projects.Project',
        on_delete=models.CASCADE,
        related_name='knowledge_documents',
        verbose_name='项目',
    )
    title = models.CharField('文档标题', max_length=300)
    content = models.TextField('文档内容', blank=True, null=True)
    doc_type = models.CharField('文档类型', max_length=20, choices=DOC_TYPE_CHOICES, default='other')
    file_path = models.CharField('文件路径', max_length=500, blank=True, null=True)
    chunk_count = models.IntegerField('分块数量', default=0)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        db_table = 'knowledge_documents'
        verbose_name = '知识文档'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class KnowledgeChunk(models.Model):
    document = models.ForeignKey(
        KnowledgeDocument,
        on_delete=models.CASCADE,
        related_name='chunks',
        verbose_name='文档',
    )
    content = models.TextField('内容块')
    embedding_id = models.CharField('向量ID', max_length=200, blank=True, null=True)
    metadata = models.JSONField('元数据', default=dict, blank=True)

    class Meta:
        db_table = 'knowledge_chunks'
        verbose_name = '知识块'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.document.title} - Chunk #{self.id}'
