"""Koneksi Neo4j. Semua halaman mengambil data lewat baca()."""
import os

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()


@st.cache_resource
def get_driver():
    """Satu driver untuk seluruh sesi aplikasi."""
    return GraphDatabase.driver(
        os.getenv("NEO4J_URI", "bolt://localhost:7687"),
        auth=(os.getenv("NEO4J_USER", "neo4j"), os.getenv("NEO4J_PASSWORD", "")),
    )


def run_query(cypher, params=None, write=False):
    """Jalankan satu query dengan parameter, hasilnya DataFrame."""
    result = get_driver().execute_query(cypher, params or {}, routing_="w" if write else "r")
    return pd.DataFrame([r.data() for r in result.records], columns=result.keys)


@st.cache_data(ttl=600, show_spinner="Menjalankan query...")
def baca(cypher, params=None):
    """Query read-only dengan cache 10 menit."""
    return run_query(cypher, params)
