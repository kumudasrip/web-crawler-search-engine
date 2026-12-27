from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.indexer import IndexerService
from backend.app.models import Base
from backend.app.models.page import Page
from backend.app.models.page_term import PageTerm
from backend.app.models.url import Url


def make_session():
    engine = create_engine(
        'sqlite:///:memory:',
        connect_args={'check_same_thread': False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine, autoflush=False)()


def test_incremental_indexing_replaces_old_terms_and_removes_pages():
    IndexerService.reset_shared_index()
    db = make_session()
    url = Url(
        url='https://example.com/index',
        normalized_url='https://example.com/index',
        url_hash='a' * 64,
        status='crawled',
    )
    db.add(url)
    db.flush()
    page = Page(url_id=url.id, title='Alpha', content='alpha beta', status='crawled')
    db.add(page)
    db.commit()

    service = IndexerService(db)
    service.index_page(page.id, page.title, page.content)
    assert service.search(['alpha']) == [page.id]

    page.title = 'Gamma'
    page.content = 'gamma delta'
    db.commit()
    service.index_page(page.id, page.title, page.content)
    assert service.search(['alpha']) == []
    assert service.search(['gamma']) == [page.id]

    service.remove_page(page.id)
    db.commit()
    assert service.search(['gamma']) == []
    assert db.query(PageTerm).filter_by(page_id=page.id).count() == 0
    db.close()


def test_indexer_supports_or_search_mode():
    IndexerService.reset_shared_index()
    db = make_session()
    service = IndexerService(db)
    service.index = service.get_index()
    service.index.index_document(1, ['python', 'search'])
    service.index.index_document(2, ['crawler'])

    assert set(service.search(['python', 'crawler'], mode='or')) == {1, 2}
    assert service.search(['python', 'crawler'], mode='and') == []
    db.close()
