import streamlit as st
# from chatbot_ui.backend.backend import workflow
from langchain_core.messages import HumanMessage
# from backend.backend_mcp_client import 
import requests
import uuid # fenerates random number
import codecs

API_BASE="http://localhost:8001"

    


#utility functions=============================================
def generate_thread_id():
    thread_id=uuid.uuid4()
    return str(thread_id)

def reset_chat():
    thread_id=generate_thread_id()
    st.session_state['thread_id']=thread_id
    st.session_state['message_history']=[]
    add_thread(st.session_state["thread_id"])
    
def add_thread(thread_id):
    if thread_id not in st.session_state["chat_thread"]:
        print("=======================inside the add_thread function======================")
        st.session_state['chat_thread'].append(thread_id)
        
def load_thread(thread_id):
    print("thread_id is",thread_id)
    print("type os thread id is",type(thread_id))
    res=requests.post(
        f"{API_BASE}/get_thread",
        json={
            "message":"",
            "thread_id":thread_id}
    )
    messages=res.json()['resultt']
    return messages

def get_threads():
    res=requests.get(
        f"{API_BASE}/threads"
    )
    res.raise_for_status()
    print("======================thread list is=====================",res.json()['threads_list'])
    return res.json()['threads_list']

decoder = codecs.getincrementaldecoder("utf-8")()

def stream_text(response):
    for chunk in response.iter_content(chunk_size=1024):
        if chunk:
            yield decoder.decode(chunk)

    # flush remaining buffered bytes
    tail = decoder.decode(b"", final=True)
    if tail:
        yield tail
#session startup============================================


if 'message_history' not in st.session_state:
    st.session_state['message_history']=[]
    
if "thread_id" not in st.session_state:
    st.session_state["thread_id"]=generate_thread_id()
    
if "chat_thread" not in st.session_state:
    
    st.session_state["chat_thread"]=get_threads()

add_thread(st.session_state["thread_id"])
 
print("=================message_history==============",st.session_state['message_history'])
print("=================thread_id==============",st.session_state['thread_id'])
print("=================chat_thread==============",st.session_state['chat_thread'])

#sidebar UI====================================================
st.sidebar.title("langgraph chatbot")
if st.sidebar.button("New Chat select"):
    reset_chat()

st.sidebar.header("My conversations")

for thread_id in st.session_state["chat_thread"][::-1]:
    thread_id=str(thread_id)
    if st.sidebar.button(thread_id):
        st.session_state['thread_id']=thread_id
        messages=load_thread(thread_id)
        
        temp_msg=[]
        if messages!='':
            for message in messages:
                if message['type']=='human':
                    role="user"
                else:
                    role="assistant"
                temp_msg.append({"role":role,"content":message['content']})
            
        st.session_state['message_history']=temp_msg
#============================================================

for message in st.session_state['message_history']:
    with st.chat_message(message['role']):
        st.text(message['content'])
        
user_input=st.chat_input("type here")

if user_input:
    st.session_state['message_history'].append({"role":"user","content":user_input})    
    with st.chat_message('user'):
        st.text(user_input)
    
    # with st.chat_message("assistant"):

    #     ai_response= st.write_stream( message.content for message,metadata in workflow.stream(
    #     {"messages":[HumanMessage(content=user_input)]},
    #     config=config,
    #     stream_mode="messages"
    # ))
    # st.session_state['message_history'].append({"role":"assistant","content":ai_response})
    
    # with st.chat_message("assistant"):
    #     res=requests.post(
    #         f"{API_BASE}/chat",
    #         json={
    #             "message":user_input,
    #             "thread_id":"1"
    #         }
    #     )
    #     ai_response=res.json()['result']
    #     st.text(ai_response)
    
    thread_id=st.session_state['thread_id']
    

 

    with st.chat_message("assistant"):
        # print("===============type==============",type(thread_id))
        res=requests.post(
            f"{API_BASE}/chat",
            json={
                "message":user_input,
                "thread_id":thread_id
            },
            stream=True
        )
        ai_response=st.write_stream(stream_text(res))
    
    
    
    
    
    # with st.chat_message("assistant"):
    #     res=requests.post(
    #         f"{API_BASE}/chat",
    #         json={
    #             "message":user_input,
    #             "thread_id":"1"
    #         },
    #         stream=True
    #     )
    #     def stream_gen():
    #         for chunk in res.iter_content(chunk_size=None,decode_unicode=True):
    #             if chunk:
    #                 yield chunk
        
    #     ai_response=st.write_stream(stream_gen())
    st.session_state['message_history'].append({"role":"assistant","content":ai_response})

# """
# 1️⃣ stream=True

# Tells requests:

# “Do not wait for full response body”

# 2️⃣ iter_content()

# Receives chunks as server sends them

# Each chunk is bytes

# 3️⃣ st.write_stream(...)

# Prints chunks as they arrive

# Mimics typing effect"""