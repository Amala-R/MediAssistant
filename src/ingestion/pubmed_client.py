import requests
import xml.etree.ElementTree as ET
import time
from typing import List, Dict, Any, Optional
from datetime import datetime

from src.config.config import Config

class PubMedClient:
    def __init__(self):
        self.config = Config()
        self.base_url = self.config.get('pubmed')['base_url']
        self.max_results = self.config.get('pubmed')['max_results']
        self.retry_attempts = self.config.get('pubmed')['retry_attempts']
        self.retry_delay = self.config.get('pubmed')['retry_delay']
        
        # PubMed API works without authentication (3 requests/second rate limit)
        self.api_key = None
        
    def search_and_fetch(self, query: str, max_results: Optional[int] = None) -> List[Dict[str, Any]]:
        """Search PubMed and fetch detailed article information"""
        max_results = max_results or self.max_results
        
        # Step 1: Search for article IDs
        article_ids = self._search_articles(query, max_results)
        
        if not article_ids:
            return []
        
        # Step 2: Fetch detailed information for articles
        articles = self._fetch_article_details(article_ids)
        
        return articles
    
    def _search_articles(self, query: str, max_results: int) -> List[str]:
        """Search PubMed for article IDs matching the query"""
        search_url = f"{self.base_url}esearch.fcgi"
        
        params = {
            'db': 'pubmed',
            'term': query,
            'retmax': max_results,
            'retmode': 'json',
            'sort': 'relevance'
        }
        
        if self.api_key:
            params['api_key'] = self.api_key
        
        try:
            response = self._make_request(search_url, params)
            data = response.json()
            
            if 'esearchresult' in data and 'idlist' in data['esearchresult']:
                return data['esearchresult']['idlist']
            else:
                print(f"No results found for query: {query}")
                return []
                
        except Exception as e:
            print(f"Error searching PubMed: {e}")
            return []
    
    def _fetch_article_details(self, article_ids: List[str]) -> List[Dict[str, Any]]:
        """Fetch detailed information for a list of article IDs"""
        if not article_ids:
            return []
        
        fetch_url = f"{self.base_url}efetch.fcgi"
        
        params = {
            'db': 'pubmed',
            'id': ','.join(article_ids),
            'retmode': 'xml'
        }
        
        if self.api_key:
            params['api_key'] = self.api_key
        
        try:
            response = self._make_request(fetch_url, params)
            articles = self._parse_xml_response(response.text)
            return articles
            
        except Exception as e:
            print(f"Error fetching article details: {e}")
            return []
    
    def _parse_xml_response(self, xml_content: str) -> List[Dict[str, Any]]:
        """Parse XML response from PubMed efetch"""
        articles = []
        
        try:
            root = ET.fromstring(xml_content)
            
            for article_elem in root.findall('.//PubmedArticle'):
                article_data = self._extract_article_data(article_elem)
                if article_data:
                    articles.append(article_data)
                    
        except ET.ParseError as e:
            print(f"Error parsing XML: {e}")
        
        return articles
    
    def _extract_article_data(self, article_elem: ET.Element) -> Optional[Dict[str, Any]]:
        """Extract relevant data from a single article XML element"""
        try:
            # Extract PMID
            pmid_elem = article_elem.find('.//PMID')
            pmid = pmid_elem.text if pmid_elem is not None else None
            
            # Extract title
            title_elem = article_elem.find('.//ArticleTitle')
            title = title_elem.text if title_elem is not None else "No title available"
            
            # Extract abstract
            abstract_parts = []
            abstract_elems = article_elem.findall('.//Abstract/AbstractText')
            for abstract_elem in abstract_elems:
                if abstract_elem.text:
                    # Handle labeled abstracts
                    label = abstract_elem.get('Label', '')
                    text = abstract_elem.text
                    if label:
                        abstract_parts.append(f"{label}: {text}")
                    else:
                        abstract_parts.append(text)
            
            abstract = ' '.join(abstract_parts) if abstract_parts else None
            
            # Extract authors
            authors = []
            author_elems = article_elem.findall('.//Author')
            for author_elem in author_elems:
                last_name = author_elem.findtext('LastName', '')
                first_name = author_elem.findtext('ForeName', '')
                if last_name:
                    full_name = f"{first_name} {last_name}".strip()
                    authors.append(full_name)
            
            # Extract publication date
            pub_date = self._extract_publication_date(article_elem)
            
            # Extract DOI
            doi = None
            doi_elems = article_elem.findall('.//ArticleId[@IdType="doi"]')
            if doi_elems:
                doi = doi_elems[0].text
            
            # Extract keywords
            keywords = []
            keyword_elems = article_elem.findall('.//Keyword')
            for keyword_elem in keyword_elems:
                if keyword_elem.text:
                    keywords.append(keyword_elem.text)
            
            # Extract journal information
            journal_elem = article_elem.find('.//Journal/Title')
            journal = journal_elem.text if journal_elem is not None else "Unknown Journal"
            
            return {
                'pmid': pmid,
                'title': title,
                'abstract': abstract,
                'authors': authors,
                'publication_date': pub_date,
                'doi': doi,
                'keywords': keywords,
                'journal': journal,
                'source': 'pubmed'
            }
            
        except Exception as e:
            print(f"Error extracting article data: {e}")
            return None
    
    def _extract_publication_date(self, article_elem: ET.Element) -> Optional[datetime]:
        """Extract publication date from article XML"""
        try:
            # Try to get the publication date from various possible locations
            date_elem = article_elem.find('.//PubDate')
            if date_elem is None:
                return None
            
            year_elem = date_elem.find('Year')
            month_elem = date_elem.find('Month')
            day_elem = date_elem.find('Day')
            
            year = int(year_elem.text) if year_elem is not None else None
            month = month_elem.text if month_elem is not None else None
            day = int(day_elem.text) if day_elem is not None else 1
            
            if not year:
                return None
            
            # Convert month name to number if necessary
            if month:
                month_map = {
                    'Jan': 1, 'Feb': 2, 'Mar': 3, 'Apr': 4, 'May': 5, 'Jun': 6,
                    'Jul': 7, 'Aug': 8, 'Sep': 9, 'Oct': 10, 'Nov': 11, 'Dec': 12
                }
                if month.isdigit():
                    month = int(month)
                else:
                    month = month_map.get(month, 1)
            else:
                month = 1
            
            return datetime(year, month, day)
            
        except Exception as e:
            print(f"Error parsing publication date: {e}")
            return None
    
    def _make_request(self, url: str, params: Dict[str, Any]) -> requests.Response:
        """Make HTTP request with retry logic"""
        for attempt in range(self.retry_attempts):
            try:
                response = requests.get(url, params=params, timeout=30)
                response.raise_for_status()
                
                # Respect PubMed's rate limiting
                time.sleep(0.34)  # ~3 requests per second max
                
                return response
                
            except requests.exceptions.RequestException as e:
                if attempt < self.retry_attempts - 1:
                    print(f"Request failed (attempt {attempt + 1}), retrying in {self.retry_delay} seconds...")
                    time.sleep(self.retry_delay)
                else:
                    raise e
    
    def get_article_by_pmid(self, pmid: str) -> Optional[Dict[str, Any]]:
        """Fetch a specific article by PMID"""
        articles = self._fetch_article_details([pmid])
        return articles[0] if articles else None 