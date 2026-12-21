import streamlit as st
import requests 
import uuid
import codecs

API_BASE= "http://localhost:8010"




#utility function=====================================
def generate_thread_id():
    thread_id=uuid.uuid4()
    return str(thread_id)

def reset_chat():
    thread_id = generate_thread_id()
    st.session_state["thread_id"]=thread_id
    st.session_state["message_history"]=[]
    add_thread(thread_id)
    
def add_thread(thread_id):
    if thread_id not in st.session_state["chat_threads"]:
        st.session_state["chat_threads"].append(thread_id)
    
def load_thread(thread_id):
    res = requests.post(
        f"{API_BASE}/get_thread",
        json={
            "message":"",
            "thread_id":thread_id
        }
    )
    messages= res.json()["result"]
    return messages

def get_threads():
    res= requests.get(
        f"{API_BASE}/threads"
    )
    print("*"*50)
    print("res is",res.json())
    print("*"*50)
    if res.json()["threads_list"]==[]:
        return []
    res.raise_for_status()
    return res.json()["threads_list"]

decoder = codecs.getincrementaldecoder("utf-8")()

def stream_text(response):
    for chunk in response.iter_content(chunk_size=1024):
        if chunk:
            yield decoder.decode(chunk)
    
    tail = decoder.decode(b"",final=True)
    if tail:
        yield tail
        
#========================================================    
if "message_history" not in st.session_state:
    st.session_state["message_history"]=[]
    
if "thread_id" not in st.session_state:
    st.session_state["thread_id"]=generate_thread_id()
    
if "chat_threads" not in st.session_state:
    st.session_state["chat_threads"]=get_threads()
    
add_thread(st.session_state["thread_id"])

#================sidebar ui========================================================    
st.sidebar.title("langgraph chatbot")
if st.sidebar.button("New Chat"):
    reset_chat()

st.sidebar.header("My conversations")

for thread_id in st.session_state["chat_threads"][::-1]:
    thread_id=str(thread_id)
    if st.sidebar.button(thread_id):
        st.session_state["thread_id"]=thread_id
        messages = load_thread(thread_id)
        
        temp_msg=[]
        if messages!="":
            for message in messages:
                if message["type"]=="human":
                    role="user"
                else:
                    role="assistant"
                temp_msg.append({"role":role,"content":message["content"]})
        st.session_state["message_history"]=temp_msg
#=====================================================

for message in st.session_state["message_history"]:
    with st.chat_message(message["role"]):
        st.text(message["content"])

user_input=st.chat_input("type here")

if user_input:
    st.session_state["message_history"].append({"role":"user","content":user_input})
    with st.chat_message("user"):
        st.text(user_input)
        
    thread_id = st.session_state["thread_id"]

    with st.chat_message("assistant"):
        res = requests.post(
            f"{API_BASE}/chat",
            json={
                "message":user_input,
                "thread_id":thread_id
            },
            stream=True
        )
        ai_response=st.write_stream(stream_text(res))
        
    st.session_state["message_history"].append({"role":"assistant","content":ai_response})
    