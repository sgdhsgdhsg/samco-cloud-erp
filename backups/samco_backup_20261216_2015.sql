--
-- PostgreSQL database dump
--

\restrict qCGDORvltwC00KlToDugxLUmMaIF5ZglZcE5mYAu7ZfeSOJHkFP5Bl48Fe6fa8o

-- Dumped from database version 18.7 (Debian 18.7-1.pgdg12+5)
-- Dumped by pg_dump version 19.0 (Postgres.app)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: public; Type: SCHEMA; Schema: -; Owner: samco_erp_db_user
--

-- *not* creating schema, since initdb creates it


ALTER SCHEMA public OWNER TO samco_erp_db_user;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: audit_logs; Type: TABLE; Schema: public; Owner: samco_erp_db_user
--

CREATE TABLE public.audit_logs (
    id integer NOT NULL,
    user_id integer,
    action character varying(100) NOT NULL,
    details text,
    ip_address character varying(50),
    "timestamp" timestamp without time zone
);


ALTER TABLE public.audit_logs OWNER TO samco_erp_db_user;

--
-- Name: audit_logs_id_seq; Type: SEQUENCE; Schema: public; Owner: samco_erp_db_user
--

CREATE SEQUENCE public.audit_logs_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.audit_logs_id_seq OWNER TO samco_erp_db_user;

--
-- Name: audit_logs_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: samco_erp_db_user
--

ALTER SEQUENCE public.audit_logs_id_seq OWNED BY public.audit_logs.id;


--
-- Name: divisions; Type: TABLE; Schema: public; Owner: samco_erp_db_user
--

CREATE TABLE public.divisions (
    id integer NOT NULL,
    name character varying(100) NOT NULL,
    code character varying(10) NOT NULL,
    is_active boolean
);


ALTER TABLE public.divisions OWNER TO samco_erp_db_user;

--
-- Name: divisions_id_seq; Type: SEQUENCE; Schema: public; Owner: samco_erp_db_user
--

CREATE SEQUENCE public.divisions_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.divisions_id_seq OWNER TO samco_erp_db_user;

--
-- Name: divisions_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: samco_erp_db_user
--

ALTER SEQUENCE public.divisions_id_seq OWNED BY public.divisions.id;


--
-- Name: inventory; Type: TABLE; Schema: public; Owner: samco_erp_db_user
--

CREATE TABLE public.inventory (
    id integer NOT NULL,
    product_id integer NOT NULL,
    quantity integer,
    location character varying(100),
    last_updated timestamp without time zone
);


ALTER TABLE public.inventory OWNER TO samco_erp_db_user;

--
-- Name: inventory_id_seq; Type: SEQUENCE; Schema: public; Owner: samco_erp_db_user
--

CREATE SEQUENCE public.inventory_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.inventory_id_seq OWNER TO samco_erp_db_user;

--
-- Name: inventory_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: samco_erp_db_user
--

ALTER SEQUENCE public.inventory_id_seq OWNED BY public.inventory.id;


--
-- Name: products; Type: TABLE; Schema: public; Owner: samco_erp_db_user
--

CREATE TABLE public.products (
    id integer NOT NULL,
    sku character varying(50) NOT NULL,
    name character varying(200) NOT NULL,
    category character varying(100),
    division_id integer NOT NULL,
    unit_price double precision
);


ALTER TABLE public.products OWNER TO samco_erp_db_user;

--
-- Name: products_id_seq; Type: SEQUENCE; Schema: public; Owner: samco_erp_db_user
--

CREATE SEQUENCE public.products_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.products_id_seq OWNER TO samco_erp_db_user;

--
-- Name: products_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: samco_erp_db_user
--

ALTER SEQUENCE public.products_id_seq OWNED BY public.products.id;


--
-- Name: purchase_items; Type: TABLE; Schema: public; Owner: samco_erp_db_user
--

CREATE TABLE public.purchase_items (
    id integer NOT NULL,
    purchase_id integer,
    product_id integer,
    quantity integer,
    unit_price double precision
);


ALTER TABLE public.purchase_items OWNER TO samco_erp_db_user;

--
-- Name: purchase_items_id_seq; Type: SEQUENCE; Schema: public; Owner: samco_erp_db_user
--

CREATE SEQUENCE public.purchase_items_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.purchase_items_id_seq OWNER TO samco_erp_db_user;

--
-- Name: purchase_items_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: samco_erp_db_user
--

ALTER SEQUENCE public.purchase_items_id_seq OWNED BY public.purchase_items.id;


--
-- Name: purchases; Type: TABLE; Schema: public; Owner: samco_erp_db_user
--

CREATE TABLE public.purchases (
    id integer NOT NULL,
    po_number character varying(30) NOT NULL,
    supplier_id integer NOT NULL,
    purchase_date timestamp without time zone,
    total double precision,
    status character varying(20),
    created_by integer
);


ALTER TABLE public.purchases OWNER TO samco_erp_db_user;

--
-- Name: purchases_id_seq; Type: SEQUENCE; Schema: public; Owner: samco_erp_db_user
--

CREATE SEQUENCE public.purchases_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.purchases_id_seq OWNER TO samco_erp_db_user;

--
-- Name: purchases_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: samco_erp_db_user
--

ALTER SEQUENCE public.purchases_id_seq OWNED BY public.purchases.id;


--
-- Name: sale_items; Type: TABLE; Schema: public; Owner: samco_erp_db_user
--

CREATE TABLE public.sale_items (
    id integer NOT NULL,
    sale_id integer,
    product_id integer,
    qty integer,
    unit_price double precision
);


ALTER TABLE public.sale_items OWNER TO samco_erp_db_user;

--
-- Name: sale_items_id_seq; Type: SEQUENCE; Schema: public; Owner: samco_erp_db_user
--

CREATE SEQUENCE public.sale_items_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.sale_items_id_seq OWNER TO samco_erp_db_user;

--
-- Name: sale_items_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: samco_erp_db_user
--

ALTER SEQUENCE public.sale_items_id_seq OWNED BY public.sale_items.id;


--
-- Name: sales; Type: TABLE; Schema: public; Owner: samco_erp_db_user
--

CREATE TABLE public.sales (
    id integer NOT NULL,
    invoice_no character varying(30) NOT NULL,
    customer character varying(150),
    sale_date timestamp without time zone,
    total double precision,
    division_id integer,
    created_by integer
);


ALTER TABLE public.sales OWNER TO samco_erp_db_user;

--
-- Name: sales_id_seq; Type: SEQUENCE; Schema: public; Owner: samco_erp_db_user
--

CREATE SEQUENCE public.sales_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.sales_id_seq OWNER TO samco_erp_db_user;

--
-- Name: sales_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: samco_erp_db_user
--

ALTER SEQUENCE public.sales_id_seq OWNED BY public.sales.id;


--
-- Name: suppliers; Type: TABLE; Schema: public; Owner: samco_erp_db_user
--

CREATE TABLE public.suppliers (
    id integer NOT NULL,
    name character varying(150) NOT NULL,
    contact character varying(50),
    email character varying(120),
    category character varying(80),
    division_id integer,
    is_active boolean,
    created_at timestamp without time zone
);


ALTER TABLE public.suppliers OWNER TO samco_erp_db_user;

--
-- Name: suppliers_id_seq; Type: SEQUENCE; Schema: public; Owner: samco_erp_db_user
--

CREATE SEQUENCE public.suppliers_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.suppliers_id_seq OWNER TO samco_erp_db_user;

--
-- Name: suppliers_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: samco_erp_db_user
--

ALTER SEQUENCE public.suppliers_id_seq OWNED BY public.suppliers.id;


--
-- Name: transfers; Type: TABLE; Schema: public; Owner: samco_erp_db_user
--

CREATE TABLE public.transfers (
    id integer NOT NULL,
    from_division_id integer NOT NULL,
    to_division_id integer NOT NULL,
    product_id integer NOT NULL,
    quantity integer NOT NULL,
    status character varying(20),
    notes text,
    created_by integer,
    created_at timestamp without time zone
);


ALTER TABLE public.transfers OWNER TO samco_erp_db_user;

--
-- Name: transfers_id_seq; Type: SEQUENCE; Schema: public; Owner: samco_erp_db_user
--

CREATE SEQUENCE public.transfers_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.transfers_id_seq OWNER TO samco_erp_db_user;

--
-- Name: transfers_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: samco_erp_db_user
--

ALTER SEQUENCE public.transfers_id_seq OWNED BY public.transfers.id;


--
-- Name: users; Type: TABLE; Schema: public; Owner: samco_erp_db_user
--

CREATE TABLE public.users (
    id integer NOT NULL,
    username character varying(80) NOT NULL,
    password_hash character varying(255) NOT NULL,
    full_name character varying(120),
    role character varying(20) NOT NULL,
    division_id integer,
    is_active boolean,
    created_at timestamp without time zone
);


ALTER TABLE public.users OWNER TO samco_erp_db_user;

--
-- Name: users_id_seq; Type: SEQUENCE; Schema: public; Owner: samco_erp_db_user
--

CREATE SEQUENCE public.users_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.users_id_seq OWNER TO samco_erp_db_user;

--
-- Name: users_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: samco_erp_db_user
--

ALTER SEQUENCE public.users_id_seq OWNED BY public.users.id;


--
-- Name: workers; Type: TABLE; Schema: public; Owner: samco_erp_db_user
--

CREATE TABLE public.workers (
    id integer NOT NULL,
    name character varying(120) NOT NULL,
    role character varying(60),
    phone character varying(40),
    division_id integer,
    is_active boolean,
    joined_at timestamp without time zone
);


ALTER TABLE public.workers OWNER TO samco_erp_db_user;

--
-- Name: workers_id_seq; Type: SEQUENCE; Schema: public; Owner: samco_erp_db_user
--

CREATE SEQUENCE public.workers_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.workers_id_seq OWNER TO samco_erp_db_user;

--
-- Name: workers_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: samco_erp_db_user
--

ALTER SEQUENCE public.workers_id_seq OWNED BY public.workers.id;


--
-- Name: audit_logs id; Type: DEFAULT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.audit_logs ALTER COLUMN id SET DEFAULT nextval('public.audit_logs_id_seq'::regclass);


--
-- Name: divisions id; Type: DEFAULT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.divisions ALTER COLUMN id SET DEFAULT nextval('public.divisions_id_seq'::regclass);


--
-- Name: inventory id; Type: DEFAULT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.inventory ALTER COLUMN id SET DEFAULT nextval('public.inventory_id_seq'::regclass);


--
-- Name: products id; Type: DEFAULT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.products ALTER COLUMN id SET DEFAULT nextval('public.products_id_seq'::regclass);


--
-- Name: purchase_items id; Type: DEFAULT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.purchase_items ALTER COLUMN id SET DEFAULT nextval('public.purchase_items_id_seq'::regclass);


--
-- Name: purchases id; Type: DEFAULT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.purchases ALTER COLUMN id SET DEFAULT nextval('public.purchases_id_seq'::regclass);


--
-- Name: sale_items id; Type: DEFAULT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.sale_items ALTER COLUMN id SET DEFAULT nextval('public.sale_items_id_seq'::regclass);


--
-- Name: sales id; Type: DEFAULT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.sales ALTER COLUMN id SET DEFAULT nextval('public.sales_id_seq'::regclass);


--
-- Name: suppliers id; Type: DEFAULT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.suppliers ALTER COLUMN id SET DEFAULT nextval('public.suppliers_id_seq'::regclass);


--
-- Name: transfers id; Type: DEFAULT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.transfers ALTER COLUMN id SET DEFAULT nextval('public.transfers_id_seq'::regclass);


--
-- Name: users id; Type: DEFAULT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.users ALTER COLUMN id SET DEFAULT nextval('public.users_id_seq'::regclass);


--
-- Name: workers id; Type: DEFAULT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.workers ALTER COLUMN id SET DEFAULT nextval('public.workers_id_seq'::regclass);


--
-- Data for Name: audit_logs; Type: TABLE DATA; Schema: public; Owner: samco_erp_db_user
--

COPY public.audit_logs (id, user_id, action, details, ip_address, "timestamp") FROM stdin;
\.


--
-- Data for Name: divisions; Type: TABLE DATA; Schema: public; Owner: samco_erp_db_user
--

COPY public.divisions (id, name, code, is_active) FROM stdin;
1	Warehouse	WH	t
2	Plastic	PL	t
3	Powder	PW	t
4	Cosmetic	CS	t
5	Media	MD	t
\.


--
-- Data for Name: inventory; Type: TABLE DATA; Schema: public; Owner: samco_erp_db_user
--

COPY public.inventory (id, product_id, quantity, location, last_updated) FROM stdin;
\.


--
-- Data for Name: products; Type: TABLE DATA; Schema: public; Owner: samco_erp_db_user
--

COPY public.products (id, sku, name, category, division_id, unit_price) FROM stdin;
1	sku-001	Napa Tablet	medim	1	0.09
2	sku-010	Extra Tablet	medim	1	0.12
3	PL-001	PET Preform	Raw	2	4.5
4	PL-002	Cap Mold	Tooling	2	990
5	PW-001	Talc Powder 5kg	Raw	3	210
6	CS-001	Lotion Base 1kg	Raw	4	680
\.


--
-- Data for Name: purchase_items; Type: TABLE DATA; Schema: public; Owner: samco_erp_db_user
--

COPY public.purchase_items (id, purchase_id, product_id, quantity, unit_price) FROM stdin;
\.


--
-- Data for Name: purchases; Type: TABLE DATA; Schema: public; Owner: samco_erp_db_user
--

COPY public.purchases (id, po_number, supplier_id, purchase_date, total, status, created_by) FROM stdin;
\.


--
-- Data for Name: sale_items; Type: TABLE DATA; Schema: public; Owner: samco_erp_db_user
--

COPY public.sale_items (id, sale_id, product_id, qty, unit_price) FROM stdin;
\.


--
-- Data for Name: sales; Type: TABLE DATA; Schema: public; Owner: samco_erp_db_user
--

COPY public.sales (id, invoice_no, customer, sale_date, total, division_id, created_by) FROM stdin;
\.


--
-- Data for Name: suppliers; Type: TABLE DATA; Schema: public; Owner: samco_erp_db_user
--

COPY public.suppliers (id, name, contact, email, category, division_id, is_active, created_at) FROM stdin;
\.


--
-- Data for Name: transfers; Type: TABLE DATA; Schema: public; Owner: samco_erp_db_user
--

COPY public.transfers (id, from_division_id, to_division_id, product_id, quantity, status, notes, created_by, created_at) FROM stdin;
\.


--
-- Data for Name: users; Type: TABLE DATA; Schema: public; Owner: samco_erp_db_user
--

COPY public.users (id, username, password_hash, full_name, role, division_id, is_active, created_at) FROM stdin;
1	admin	scrypt:32768:8:1$ybp49p0qxQIxDtzt$b8155074d420672585f6ab50a544f01dde8a9a869aad5a5a3029a97452ebe3dd4adc6726d32616125b40d36eb9c4d93e45ea8df28872f5f48a6c2830f568c650	System Admin	admin	1	t	2026-12-15 14:17:51.25649
2	manager_wh	scrypt:32768:8:1$TTLtPw38Bck13zr5$0359c48faba2ca52e8e6fe5de2eab7fe1e534bf988d89379cb41eebf89fdf3fe37d14a130928a505469e3e98bbdee609cba251771ef5399500bacf345f039f8b	Rahim Uddin	manager	1	t	2026-12-15 14:17:52.156461
3	worker_md	scrypt:32768:8:1$JcxdhlFtXcgAAdCN$b2028cdf4680ddb75ecdff901a867140ebcd734e6a8ab25178edd7ce894ec7e9a80c8f60ca10780f37b754f65353b97586ceed7dba17ccf4c61626d67a96774b	Karim Hossain	user	5	t	2026-12-15 14:17:52.963146
4	viewer_cs	scrypt:32768:8:1$vAUTWQ5YOGabTM3i$0fbeb21d357c21accb2b0209b730cc2e0a387df5da540772c06bfee20aa78bb1db0a03393ad8ea593764f74f3c2993b1e0a07cf949236c46255c9a51978ad30a	Fatema Begum	viewer	4	t	2026-12-15 14:17:53.768336
\.


--
-- Data for Name: workers; Type: TABLE DATA; Schema: public; Owner: samco_erp_db_user
--

COPY public.workers (id, name, role, phone, division_id, is_active, joined_at) FROM stdin;
\.


--
-- Name: audit_logs_id_seq; Type: SEQUENCE SET; Schema: public; Owner: samco_erp_db_user
--

SELECT pg_catalog.setval('public.audit_logs_id_seq', 1, false);


--
-- Name: divisions_id_seq; Type: SEQUENCE SET; Schema: public; Owner: samco_erp_db_user
--

SELECT pg_catalog.setval('public.divisions_id_seq', 5, true);


--
-- Name: inventory_id_seq; Type: SEQUENCE SET; Schema: public; Owner: samco_erp_db_user
--

SELECT pg_catalog.setval('public.inventory_id_seq', 1, false);


--
-- Name: products_id_seq; Type: SEQUENCE SET; Schema: public; Owner: samco_erp_db_user
--

SELECT pg_catalog.setval('public.products_id_seq', 6, true);


--
-- Name: purchase_items_id_seq; Type: SEQUENCE SET; Schema: public; Owner: samco_erp_db_user
--

SELECT pg_catalog.setval('public.purchase_items_id_seq', 1, false);


--
-- Name: purchases_id_seq; Type: SEQUENCE SET; Schema: public; Owner: samco_erp_db_user
--

SELECT pg_catalog.setval('public.purchases_id_seq', 1, false);


--
-- Name: sale_items_id_seq; Type: SEQUENCE SET; Schema: public; Owner: samco_erp_db_user
--

SELECT pg_catalog.setval('public.sale_items_id_seq', 1, false);


--
-- Name: sales_id_seq; Type: SEQUENCE SET; Schema: public; Owner: samco_erp_db_user
--

SELECT pg_catalog.setval('public.sales_id_seq', 1, false);


--
-- Name: suppliers_id_seq; Type: SEQUENCE SET; Schema: public; Owner: samco_erp_db_user
--

SELECT pg_catalog.setval('public.suppliers_id_seq', 1, false);


--
-- Name: transfers_id_seq; Type: SEQUENCE SET; Schema: public; Owner: samco_erp_db_user
--

SELECT pg_catalog.setval('public.transfers_id_seq', 1, false);


--
-- Name: users_id_seq; Type: SEQUENCE SET; Schema: public; Owner: samco_erp_db_user
--

SELECT pg_catalog.setval('public.users_id_seq', 4, true);


--
-- Name: workers_id_seq; Type: SEQUENCE SET; Schema: public; Owner: samco_erp_db_user
--

SELECT pg_catalog.setval('public.workers_id_seq', 1, false);


--
-- Name: audit_logs audit_logs_pkey; Type: CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_pkey PRIMARY KEY (id);


--
-- Name: divisions divisions_code_key; Type: CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.divisions
    ADD CONSTRAINT divisions_code_key UNIQUE (code);


--
-- Name: divisions divisions_name_key; Type: CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.divisions
    ADD CONSTRAINT divisions_name_key UNIQUE (name);


--
-- Name: divisions divisions_pkey; Type: CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.divisions
    ADD CONSTRAINT divisions_pkey PRIMARY KEY (id);


--
-- Name: inventory inventory_pkey; Type: CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.inventory
    ADD CONSTRAINT inventory_pkey PRIMARY KEY (id);


--
-- Name: inventory inventory_product_id_key; Type: CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.inventory
    ADD CONSTRAINT inventory_product_id_key UNIQUE (product_id);


--
-- Name: products products_pkey; Type: CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.products
    ADD CONSTRAINT products_pkey PRIMARY KEY (id);


--
-- Name: products products_sku_key; Type: CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.products
    ADD CONSTRAINT products_sku_key UNIQUE (sku);


--
-- Name: purchase_items purchase_items_pkey; Type: CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.purchase_items
    ADD CONSTRAINT purchase_items_pkey PRIMARY KEY (id);


--
-- Name: purchases purchases_pkey; Type: CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.purchases
    ADD CONSTRAINT purchases_pkey PRIMARY KEY (id);


--
-- Name: purchases purchases_po_number_key; Type: CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.purchases
    ADD CONSTRAINT purchases_po_number_key UNIQUE (po_number);


--
-- Name: sale_items sale_items_pkey; Type: CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.sale_items
    ADD CONSTRAINT sale_items_pkey PRIMARY KEY (id);


--
-- Name: sales sales_invoice_no_key; Type: CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.sales
    ADD CONSTRAINT sales_invoice_no_key UNIQUE (invoice_no);


--
-- Name: sales sales_pkey; Type: CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.sales
    ADD CONSTRAINT sales_pkey PRIMARY KEY (id);


--
-- Name: suppliers suppliers_pkey; Type: CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.suppliers
    ADD CONSTRAINT suppliers_pkey PRIMARY KEY (id);


--
-- Name: transfers transfers_pkey; Type: CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.transfers
    ADD CONSTRAINT transfers_pkey PRIMARY KEY (id);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: users users_username_key; Type: CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_username_key UNIQUE (username);


--
-- Name: workers workers_pkey; Type: CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.workers
    ADD CONSTRAINT workers_pkey PRIMARY KEY (id);


--
-- Name: audit_logs audit_logs_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id);


--
-- Name: inventory inventory_product_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.inventory
    ADD CONSTRAINT inventory_product_id_fkey FOREIGN KEY (product_id) REFERENCES public.products(id);


--
-- Name: products products_division_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.products
    ADD CONSTRAINT products_division_id_fkey FOREIGN KEY (division_id) REFERENCES public.divisions(id);


--
-- Name: purchase_items purchase_items_product_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.purchase_items
    ADD CONSTRAINT purchase_items_product_id_fkey FOREIGN KEY (product_id) REFERENCES public.products(id);


--
-- Name: purchase_items purchase_items_purchase_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.purchase_items
    ADD CONSTRAINT purchase_items_purchase_id_fkey FOREIGN KEY (purchase_id) REFERENCES public.purchases(id);


--
-- Name: purchases purchases_created_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.purchases
    ADD CONSTRAINT purchases_created_by_fkey FOREIGN KEY (created_by) REFERENCES public.users(id);


--
-- Name: purchases purchases_supplier_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.purchases
    ADD CONSTRAINT purchases_supplier_id_fkey FOREIGN KEY (supplier_id) REFERENCES public.suppliers(id);


--
-- Name: sale_items sale_items_product_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.sale_items
    ADD CONSTRAINT sale_items_product_id_fkey FOREIGN KEY (product_id) REFERENCES public.products(id);


--
-- Name: sale_items sale_items_sale_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.sale_items
    ADD CONSTRAINT sale_items_sale_id_fkey FOREIGN KEY (sale_id) REFERENCES public.sales(id);


--
-- Name: sales sales_created_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.sales
    ADD CONSTRAINT sales_created_by_fkey FOREIGN KEY (created_by) REFERENCES public.users(id);


--
-- Name: sales sales_division_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.sales
    ADD CONSTRAINT sales_division_id_fkey FOREIGN KEY (division_id) REFERENCES public.divisions(id);


--
-- Name: suppliers suppliers_division_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.suppliers
    ADD CONSTRAINT suppliers_division_id_fkey FOREIGN KEY (division_id) REFERENCES public.divisions(id);


--
-- Name: transfers transfers_created_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.transfers
    ADD CONSTRAINT transfers_created_by_fkey FOREIGN KEY (created_by) REFERENCES public.users(id);


--
-- Name: transfers transfers_from_division_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.transfers
    ADD CONSTRAINT transfers_from_division_id_fkey FOREIGN KEY (from_division_id) REFERENCES public.divisions(id);


--
-- Name: transfers transfers_product_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.transfers
    ADD CONSTRAINT transfers_product_id_fkey FOREIGN KEY (product_id) REFERENCES public.products(id);


--
-- Name: transfers transfers_to_division_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.transfers
    ADD CONSTRAINT transfers_to_division_id_fkey FOREIGN KEY (to_division_id) REFERENCES public.divisions(id);


--
-- Name: users users_division_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_division_id_fkey FOREIGN KEY (division_id) REFERENCES public.divisions(id);


--
-- Name: workers workers_division_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: samco_erp_db_user
--

ALTER TABLE ONLY public.workers
    ADD CONSTRAINT workers_division_id_fkey FOREIGN KEY (division_id) REFERENCES public.divisions(id);


--
-- Name: DEFAULT PRIVILEGES FOR SEQUENCES; Type: DEFAULT ACL; Schema: -; Owner: postgres
--

ALTER DEFAULT PRIVILEGES FOR ROLE postgres GRANT ALL ON SEQUENCES TO samco_erp_db_user;


--
-- Name: DEFAULT PRIVILEGES FOR TYPES; Type: DEFAULT ACL; Schema: -; Owner: postgres
--

ALTER DEFAULT PRIVILEGES FOR ROLE postgres GRANT ALL ON TYPES TO samco_erp_db_user;


--
-- Name: DEFAULT PRIVILEGES FOR FUNCTIONS; Type: DEFAULT ACL; Schema: -; Owner: postgres
--

ALTER DEFAULT PRIVILEGES FOR ROLE postgres GRANT ALL ON FUNCTIONS TO samco_erp_db_user;


--
-- Name: DEFAULT PRIVILEGES FOR TABLES; Type: DEFAULT ACL; Schema: -; Owner: postgres
--

ALTER DEFAULT PRIVILEGES FOR ROLE postgres GRANT ALL ON TABLES TO samco_erp_db_user;


--
-- PostgreSQL database dump complete
--

\unrestrict qCGDORvltwC00KlToDugxLUmMaIF5ZglZcE5mYAu7ZfeSOJHkFP5Bl48Fe6fa8o

