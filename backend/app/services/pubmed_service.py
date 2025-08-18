"""
PubMed search service implementation using Bio.Entrez.
"""
from Bio import Entrez
from datetime import datetime, date
from typing import List, Optional, Dict, Any
import xml.etree.ElementTree as ET
from ..schemas.paper import PaperSearchResult


class PubMedService:
    """Service for searching papers from PubMed using Bio.Entrez."""
    
    def __init__(self, email: str = "user@example.com"):
        """
        Initialize PubMed service.
        
        Args:
            email: Email address for Entrez API (required by NCBI)
        """
        Entrez.email = email
        Entrez.tool = "AcademicPaperManager"
    
    async def search_papers(
        self,
        query: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        max_results: int = 100
    ) -> List[PaperSearchResult]:
        """
        Search papers from PubMed with keyword and date range filtering.
        
        Args:
            query: Search keywords
            start_date: Start date for filtering (optional)
            end_date: End date for filtering (optional)
            max_results: Maximum number of results to return
            
        Returns:
            List of normalized paper search results
        """
        try:
            # Build search query
            search_query = self._build_search_query(query, start_date, end_date)
            
            # Search for paper IDs
            search_handle = Entrez.esearch(
                db="pubmed",
                term=search_query,
                retmax=max_results,
                sort="pub_date",
                retmode="xml"
            )
            search_results = Entrez.read(search_handle)
            search_handle.close()
            
            # Get paper IDs
            id_list = search_results["IdList"]
            
            if not id_list:
                return []
            
            # Fetch detailed information for papers
            fetch_handle = Entrez.efetch(
                db="pubmed",
                id=id_list,
                rettype="medline",
                retmode="xml"
            )
            papers_data = Entrez.read(fetch_handle)
            fetch_handle.close()
            
            # Parse and normalize results
            results = []
            for paper_data in papers_data["PubmedArticle"]:
                try:
                    normalized_paper = self._normalize_paper(paper_data)
                    if normalized_paper:
                        results.append(normalized_paper)
                except Exception as e:
                    # Skip papers that can't be parsed
                    print(f"Warning: Failed to parse PubMed paper: {str(e)}")
                    continue
            
            return results
            
        except Exception as e:
            raise Exception(f"PubMed search failed: {str(e)}")
    
    def _build_search_query(
        self,
        query: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> str:
        """
        Build PubMed search query string.
        
        Args:
            query: Base search keywords
            start_date: Start date for filtering
            end_date: End date for filtering
            
        Returns:
            Formatted search query string
        """
        # Start with basic query
        search_parts = [f"({query})"]
        
        # Add date range if specified
        if start_date or end_date:
            if start_date and end_date:
                # Format: ("2023/01/01"[Date - Publication] : "2023/12/31"[Date - Publication])
                start_str = start_date.strftime("%Y/%m/%d")
                end_str = end_date.strftime("%Y/%m/%d")
                search_parts.append(f'("{start_str}"[Date - Publication] : "{end_str}"[Date - Publication])')
            elif start_date:
                start_str = start_date.strftime("%Y/%m/%d")
                search_parts.append(f'"{start_str}"[Date - Publication] : 3000[Date - Publication]')
            elif end_date:
                end_str = end_date.strftime("%Y/%m/%d")
                search_parts.append(f'1900[Date - Publication] : "{end_str}"[Date - Publication]')
        
        return " AND ".join(search_parts)
    
    def _normalize_paper(self, paper_data: Dict[str, Any]) -> Optional[PaperSearchResult]:
        """
        Normalize PubMed paper result to common format.
        
        Args:
            paper_data: PubMed paper data from Entrez
            
        Returns:
            Normalized paper search result or None if parsing fails
        """
        try:
            medline_citation = paper_data["MedlineCitation"]
            article = medline_citation["Article"]
            
            # Extract PMID
            pmid = str(medline_citation["PMID"])
            
            # Extract title
            title = article.get("ArticleTitle", "").strip()
            if not title:
                return None
            
            # Extract authors
            authors_list = []
            if "AuthorList" in article:
                for author in article["AuthorList"]:
                    if "LastName" in author and "ForeName" in author:
                        authors_list.append(f"{author['ForeName']} {author['LastName']}")
                    elif "CollectiveName" in author:
                        authors_list.append(author["CollectiveName"])
            
            authors = ", ".join(authors_list) if authors_list else "Unknown"
            
            # Extract journal
            journal = ""
            if "Journal" in article:
                journal_info = article["Journal"]
                if "Title" in journal_info:
                    journal = journal_info["Title"]
                elif "ISOAbbreviation" in journal_info:
                    journal = journal_info["ISOAbbreviation"]
            
            # Extract publication date
            published_date = None
            if "Journal" in article and "JournalIssue" in article["Journal"]:
                pub_date_info = article["Journal"]["JournalIssue"].get("PubDate", {})
                published_date = self._parse_pubmed_date(pub_date_info)
            
            # If no journal date, try article date
            if not published_date and "ArticleDate" in article:
                article_dates = article["ArticleDate"]
                if article_dates:
                    published_date = self._parse_pubmed_date(article_dates[0])
            
            # Extract abstract
            abstract = ""
            if "Abstract" in article and "AbstractText" in article["Abstract"]:
                abstract_parts = article["Abstract"]["AbstractText"]
                if isinstance(abstract_parts, list):
                    abstract = " ".join([str(part) for part in abstract_parts])
                else:
                    abstract = str(abstract_parts)
            
            # Create entry URL
            entry_url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
            
            return PaperSearchResult(
                source="pubmed",
                external_id=pmid,
                title=title,
                authors=authors,
                journal=journal,
                published_date=published_date,
                abstract=abstract.strip(),
                pdf_url=None,  # PubMed doesn't provide direct PDF URLs
                entry_url=entry_url,
                categories=None
            )
            
        except Exception as e:
            print(f"Error parsing PubMed paper: {str(e)}")
            return None
    
    def _parse_pubmed_date(self, date_info: Dict[str, Any]) -> Optional[date]:
        """
        Parse PubMed date information to Python date object.
        
        Args:
            date_info: Date information from PubMed XML
            
        Returns:
            Parsed date or None if parsing fails
        """
        try:
            year = int(date_info.get("Year", 0))
            month = int(date_info.get("Month", 1))
            day = int(date_info.get("Day", 1))
            
            if year > 0:
                # Ensure valid month and day
                month = max(1, min(12, month))
                day = max(1, min(31, day))
                
                return date(year, month, day)
        except (ValueError, TypeError):
            pass
        
        return None